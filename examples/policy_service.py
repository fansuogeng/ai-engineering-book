"""Loopback-only HTTP smoke test for Chapters 10 and 11."""

import argparse
import json
import sys
from dataclasses import asdict
from time import perf_counter
from uuid import uuid4
from wsgiref.simple_server import WSGIRequestHandler, make_server

from policy_assistant import (
    ANSWER_SCHEMA, answer_question, fixture_model, load_passages, ollama_chat, retrieve,
)


MAX_REQUEST_BYTES = 4_096


class DemoRequestHandler(WSGIRequestHandler):
    def log_message(self, format, *args):
        # The application emits an allowlisted event below instead.
        pass


def json_response(start_response, status, data, *, headers=()):
    content = json.dumps(data).encode()
    start_response(status, [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(content))),
        ("Cache-Control", "no-store"),
        *headers,
    ])
    return [content]


def create_app(passages, *, generate=fixture_model, model_name="fixture",
               release="book-demo", emit=None):
    if emit is None:
        def emit(event):
            print(json.dumps(event), file=sys.stderr, flush=True)

    def app(environ, start_response):
        route = environ["PATH_INFO"]
        method = environ["REQUEST_METHOD"]
        if route == "/health" and method == "GET":
            return json_response(start_response, "200 OK", {"status": "ok"})
        if route not in {"/health", "/ask"}:
            return json_response(start_response, "404 Not Found", {"error": "not_found"})
        if route != "/ask" or method != "POST":
            return json_response(
                start_response, "405 Method Not Allowed", {"error": "method_not_allowed"},
                headers=[("Allow", "POST" if route == "/ask" else "GET")],
            )
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        if length > MAX_REQUEST_BYTES:
            return json_response(start_response, "413 Content Too Large", {"error": "body_too_large"})
        try:
            if length <= 0:
                raise ValueError("Request body is required")
            payload = json.loads(environ["wsgi.input"].read(length))
            question = payload.get("question") if isinstance(payload, dict) else None
            if not isinstance(question, str) or not question.strip():
                raise ValueError("Question is required")
        except ValueError:
            return json_response(start_response, "400 Bad Request", {"error": "invalid_question"})

        started = perf_counter()
        selected = retrieve(question, passages, audiences={"staff"}, expand=True)
        retrieved = perf_counter()
        outcome = answer_question(question, selected, generate)
        finished = perf_counter()
        request_id = uuid4().hex
        emit({
            "request_id": request_id, "release": release, "model": model_name,
            "outcome": outcome.status, "candidate_count": len(selected),
            "retrieval_ms": round((retrieved - started) * 1000, 2),
            "answer_stage_ms": round((finished - retrieved) * 1000, 2),
            "total_ms": round((finished - started) * 1000, 2),
        })
        code = "503 Service Unavailable" if outcome.status == "unavailable" else "200 OK"
        return json_response(start_response, code, {**asdict(outcome), "request_id": request_id})

    return app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--model", help="Name of an installed Ollama model")
    args = parser.parse_args()
    generate = fixture_model
    if args.model:
        def generate(messages):
            return ollama_chat(args.model, messages, output_schema=ANSWER_SCHEMA)

    app = create_app(load_passages(), generate=generate, model_name=args.model or "fixture")
    with make_server("127.0.0.1", args.port, app, handler_class=DemoRequestHandler) as server:
        print(f"Listening on http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
