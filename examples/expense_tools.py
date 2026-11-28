"""Single-tool expense lookup for Chapters 7 and 8."""

import argparse
import json
import re
from urllib.error import URLError

from policy_assistant import ollama_chat


TOOL_NAME = "lookup_expense_claim"
TOOL_DESCRIPTION = "Look up the status of an expense claim by its exact claim ID."
DEMO_EMPLOYEE = "employee-alex"
CLAIM_PATTERN = r"EXP-[0-9]{4}"
CLAIMS = {
    "EXP-1042": ("employee-alex", "pending review"),
    "EXP-2031": ("employee-blair", "approved"),
}
INPUT_SCHEMA = {
    "type": "object",
    "properties": {"claim_id": {"type": "string", "pattern": f"^{CLAIM_PATTERN}$"}},
    "required": ["claim_id"],
    "additionalProperties": False,
}


def lookup_expense_claim(claim_id, *, employee_id):
    record = CLAIMS.get(claim_id)
    if record is None or record[0] != employee_id:
        return {"status": "not_found"}
    return {"status": "found", "claim_id": claim_id, "claim_status": record[1]}


def propose_call(question, name, description, schema, model=None):
    if model is None:
        match = re.search(rf"\b{CLAIM_PATTERN}\b", question)
        if not match:
            return []
        return [{"function": {"name": name, "arguments": {"claim_id": match[0]}}}]
    try:
        message = ollama_chat(
            model,
            [
                {"role": "system", "content": (
                    "Use the lookup tool only to check an expense claim with an "
                    "explicit ID in the question. Never invent a claim ID."
                )},
                {"role": "user", "content": question},
            ],
            tools=[{"type": "function", "function": {
                "name": name, "description": description, "parameters": schema,
            }}],
        )
    except (URLError, TimeoutError, ValueError, KeyError):
        return None
    if not isinstance(message, dict):
        return None
    return message.get("tool_calls") or []


def validate_call(calls, question):
    if not isinstance(calls, list) or len(calls) != 1:
        return None
    call = calls[0]
    function = call.get("function") if isinstance(call, dict) else None
    if not isinstance(function, dict) or function.get("name") != TOOL_NAME:
        return None
    arguments = function.get("arguments")
    if not isinstance(arguments, dict) or set(arguments) != {"claim_id"}:
        return None
    claim_id = arguments["claim_id"]
    if not isinstance(claim_id, str) or not re.fullmatch(CLAIM_PATTERN, claim_id):
        return None
    mentioned_ids = set(re.findall(rf"\b{CLAIM_PATTERN}\b", question))
    if mentioned_ids != {claim_id}:
        return None
    return claim_id


def lookup_locally(calls, question, *, employee_id, lookup=lookup_expense_claim):
    if calls is None:
        return {"status": "unavailable"}
    if calls == []:
        return {"status": "no_call"}
    claim_id = validate_call(calls, question)
    if claim_id is None:
        return {"status": "invalid_call"}
    try:
        return lookup(claim_id, employee_id=employee_id)
    except TimeoutError:
        return {"status": "unavailable"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--model", help="Name of an installed Ollama tool-capable model")
    args = parser.parse_args()
    calls = propose_call(args.question, TOOL_NAME, TOOL_DESCRIPTION, INPUT_SCHEMA, args.model)
    result = lookup_locally(calls, args.question, employee_id=DEMO_EMPLOYEE)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
