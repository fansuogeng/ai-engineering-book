"""Answer a bounded set of policy and claim-status questions using local data."""

import argparse
import json
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass

from expense_tools import CLAIM_PATTERN, DEMO_EMPLOYEE, lookup_expense_claim
from policy_assistant import Passage, load_passages


POLICY_SECTIONS = {
    "deadline": "deadline",
    "receipts": "receipts",
}
CLAIM_STEP = "claim-status"
STEPS = (*POLICY_SECTIONS, CLAIM_STEP)
CLAIM_STATES = {"pending review", "approved"}
EMPLOYEES = {"alex": DEMO_EMPLOYEE, "blair": "employee-blair"}


@dataclass(frozen=True)
class AnswerPart:
    step: str
    status: str
    message: str
    source: str | None = None
    claim_id: str | None = None
    claim_status: str | None = None


@dataclass(frozen=True)
class WorkflowResult:
    status: str
    parts: tuple[AnswerPart, ...]


def validate_steps(requested: Sequence[str]) -> tuple[str, ...]:
    if not requested or len(requested) > len(STEPS):
        raise ValueError("Choose between one and three steps.")
    steps = tuple(requested)
    if any(step not in STEPS for step in steps):
        raise ValueError("Choose a supported step.")
    if len(set(steps)) != len(steps):
        raise ValueError("Choose each step at most once.")
    return steps


def policy_part(step, passages: tuple[Passage, ...] | None, *, audiences):
    if passages is None:
        return AnswerPart(step, "unavailable", "The policy source is temporarily unavailable.")
    section = POLICY_SECTIONS[step]
    passage_id = rf"expenses@[^/]+/{section}"
    matches = [
        passage for passage in passages
        if passage.audience in audiences and re.fullmatch(passage_id, passage.id)
    ]
    if len(matches) == 1:
        passage = matches[0]
        return AnswerPart(step, "answered", passage.text, source=passage.id)
    if matches:
        return AnswerPart(step, "unavailable", "The active policy could not be verified.")
    return AnswerPart(step, "abstained", "I couldn't verify this from the available policies.")


def claim_part(claim_id, *, employee_id, lookup):
    if not isinstance(claim_id, str) or not re.fullmatch(CLAIM_PATTERN, claim_id):
        return AnswerPart(
            CLAIM_STEP, "needs_input", "Provide one claim ID in the form EXP-1042."
        )
    try:
        record = lookup(claim_id, employee_id=employee_id)
    except TimeoutError:
        return AnswerPart(CLAIM_STEP, "unavailable", "The claim lookup is temporarily unavailable.")
    if isinstance(record, dict) and record.get("status") == "not_found":
        return AnswerPart(
            CLAIM_STEP, "not_found", "I couldn't find a claim you can view with that ID."
        )
    if (
        isinstance(record, dict)
        and record.get("status") == "found"
        and record.get("claim_id") == claim_id
        and isinstance(record.get("claim_status"), str)
        and record["claim_status"] in CLAIM_STATES
    ):
        state = record["claim_status"]
        return AnswerPart(
            CLAIM_STEP, "answered", f"Claim {claim_id} is {state}.",
            claim_id=claim_id, claim_status=state,
        )
    return AnswerPart(CLAIM_STEP, "unavailable", "The claim response could not be verified.")


def run_workflow(
    requested: Sequence[str],
    *,
    employee_id,
    audiences,
    claim_id=None,
    read_policies=load_passages,
    lookup=lookup_expense_claim,
) -> WorkflowResult:
    steps = validate_steps(requested)
    audiences = frozenset(audiences)
    passages = None
    if any(step in POLICY_SECTIONS for step in steps):
        try:
            passages = tuple(read_policies())
        except (OSError, ValueError, KeyError):
            # Treat an unreadable snapshot as unavailable for its policy steps.
            pass

    parts = tuple(
        claim_part(claim_id, employee_id=employee_id, lookup=lookup)
        if step == CLAIM_STEP
        else policy_part(step, passages, audiences=audiences)
        for step in steps
    )
    answers = sum(part.status == "answered" for part in parts)
    if answers == len(parts):
        status = "complete"
    elif answers:
        status = "partial"
    else:
        status = "incomplete"
    return WorkflowResult(status, parts)


def fail_policy_read():
    raise OSError("Simulated policy read error.")


def time_out_lookup(claim_id, *, employee_id):
    raise TimeoutError("Simulated claim read timeout.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step", choices=STEPS, action="append", required=True)
    parser.add_argument("--claim-id", help="One fictional claim ID supplied by the reader.")
    parser.add_argument("--employee", choices=EMPLOYEES, default="alex", help="Demo identity only.")
    parser.add_argument("--simulate-policy-error", action="store_true")
    parser.add_argument("--simulate-claim-timeout", action="store_true")
    args = parser.parse_args()
    try:
        result = run_workflow(
            args.step,
            employee_id=EMPLOYEES[args.employee],
            audiences={"staff"},
            claim_id=args.claim_id,
            read_policies=fail_policy_read if args.simulate_policy_error else load_passages,
            lookup=time_out_lookup if args.simulate_claim_timeout else lookup_expense_claim,
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(asdict(result), indent=2))


if __name__ == "__main__":
    main()
