"""Compare citation validation with a separate review of answer support."""

import json

from policy_assistant import load_passages, parse_answer


def main():
    source = next(p for p in load_passages() if p.id == "expenses@1/receipts")
    supported = {
        "status": "answer",
        "answer": "The receipt rule applies to claims over $50.",
        "source": source.id,
        "quote": source.text,
    }
    cases = (
        ("supported answer", supported, "supported"),
        ("invented source", {**supported, "source": "expenses@2/receipts"}, "reject"),
        ("misquoted text", {**supported, "quote": "Receipts are required at $50."}, "reject"),
        ("unsupported claim", {**supported, "answer": "The reimbursement cap is $50."}, "reject"),
    )
    for label, payload, expected_review in cases:
        result = parse_answer(json.dumps(payload), [source])
        print(f"{label}: parser={result.status}; expected review={expected_review}")


if __name__ == "__main__":
    main()
