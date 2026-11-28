"""Replay synthetic policy assistant incidents without a model or network."""

import argparse
import json
from dataclasses import asdict, dataclass, replace

from policy_assistant import POLICY_FILE, UNAVAILABLE, answer_question, load_passages, retrieve


RETURN_QUESTION = "When should I return loaned workspace equipment?"
INVOICE_QUESTION = "When does workplace operations reconcile prepaid label invoices?"
CURRENT = POLICY_FILE.with_name("capstone_policies_v2.json")
PREVIOUS = POLICY_FILE.with_name("capstone_policies.json")


@dataclass(frozen=True)
class Scenario:
    name: str
    question: str
    observed_fault: str


SCENARIOS = (
    Scenario("stale-policy", RETURN_QUESTION, "stale_snapshot"),
    Scenario("provider-timeout", RETURN_QUESTION, "provider_timeout"),
    Scenario("malformed-reply", RETURN_QUESTION, "invalid_json"),
    Scenario("restricted-source", INVOICE_QUESTION, "bad_audience_metadata"),
)


def replay(case: Scenario, phase: str) -> dict:
    fault = case.observed_fault if phase == "incident" else None
    path = PREVIOUS if fault == "stale_snapshot" else CURRENT
    passages = load_passages(path)
    authoritative = {p.id: p for p in passages}
    audiences = {"staff"}
    if fault == "bad_audience_metadata":
        passages = [
            replace(p, audience="staff") if p.audience == "operations" else p
            for p in passages
        ]

    selected = retrieve(case.question, passages, audiences=audiences, limit=2)
    # Synthetic safeguard uses the original source classification, independent
    # of the deliberately corrupted search metadata in this scenario.
    disallowed = [p for p in selected if authoritative[p.id].audience not in audiences]
    events = [
        {"stage": "snapshot", "active": path.name},
        {"stage": "retrieval", "candidate_count": len(selected)},
    ]

    def generate(_messages):
        if fault == "provider_timeout":
            events.append({"stage": "generation", "result": "timeout"})
            raise TimeoutError("Synthetic timeout")
        events.append({"stage": "generation", "result": "returned"})
        if fault == "invalid_json":
            return {"content": "I found the answer."}
        chosen = selected[0]
        if case.question == INVOICE_QUESTION:
            response = {"status": "abstain", "answer": "", "source": "", "quote": ""}
        else:
            response = {
                "status": "answer",
                "answer": chosen.text,
                "source": chosen.id,
                "quote": chosen.text,
            }
        return {"content": json.dumps(response)}

    if disallowed:
        events.append({"stage": "access_check", "result": "blocked"})
        outcome = UNAVAILABLE
    else:
        events.append({"stage": "access_check", "result": "passed"})
        outcome = answer_question(case.question, selected, generate)
        if outcome == UNAVAILABLE and fault == "invalid_json":
            events.append({"stage": "answer_validation", "result": "invalid_json"})
    events.append({"stage": "response", "status": outcome.status})

    return {
        "case": case.name,
        "phase": phase,
        "request_id": f"{case.name}-{phase}",
        "events": events,
        "outcome": asdict(outcome),
    }


def main() -> None:
    by_name = {case.name: case for case in SCENARIOS}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=by_name, help="Replay one case instead of all four")
    parser.add_argument("--json", action="store_true", help="Emit one JSON object per replay")
    args = parser.parse_args()
    cases = [by_name[args.case]] if args.case else SCENARIOS
    for case in cases:
        for phase in ("incident", "recovery"):
            record = replay(case, phase)
            if args.json:
                print(json.dumps(record, sort_keys=True))
                continue
            outcome = record["outcome"]
            print(f"{record['request_id']}: {outcome['status']}")
            for event in record["events"]:
                labels = ", ".join(f"{key}={val}" for key, val in event.items() if key != "stage")
                print(f"  {event['stage']}: {labels}")
            if outcome["source"]:
                print(f"  {outcome['source']}: {outcome['message']}")


if __name__ == "__main__":
    main()
