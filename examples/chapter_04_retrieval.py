"""Inspect ranked evidence and compare lexical query expansion."""

import argparse
from pathlib import Path

from policy_assistant import POLICY_FILE, load_passages, retrieve, terms


CASES = (
    ("Where can I change my password?", "accounts@1/password-reset"),
    ("Where do I reset my password?", "accounts@1/password-reset"),
    ("Where can I change my display name?", "accounts@1/display-name"),
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?")
    parser.add_argument("--limit", type=int, choices=range(1, 11), default=1)
    parser.add_argument("--expand", action="store_true")
    parser.add_argument("--policies", type=Path, default=POLICY_FILE)
    args = parser.parse_args()
    passages = load_passages(args.policies)
    if args.question:
        candidates = retrieve(
            args.question, passages, audiences={"staff"}, limit=args.limit, expand=args.expand,
        )
        query = terms(args.question, expand=args.expand)
        for passage in candidates:
            matches = ", ".join(sorted(query & terms(passage.text)))
            print(f"{passage.id}: {passage.text} [matched {matches}]")
    else:
        if args.policies != POLICY_FILE:
            parser.error("Supply a question when using a custom policy snapshot.")
        for expand in (False, True):
            hits = sum(
                source in {
                    p.id for p in retrieve(
                        question, passages, audiences={"staff"}, limit=args.limit, expand=expand,
                    )
                }
                for question, source in CASES
            )
            print(f"expand={expand}: hit rate at {args.limit} = {hits}/{len(CASES)}")


if __name__ == "__main__":
    main()
