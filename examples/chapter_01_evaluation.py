"""Run the document-assistant evaluations from Chapter 1."""

import re
from dataclasses import dataclass


POLICIES = {
    "expenses": "Submit expense claims within 30 days of purchase.",
    "receipts": "Receipts are required for expense claims over $50.",
    "remote-work": "Employees may work remotely up to two days per week.",
    "passwords": "Reset your password through the employee self-service portal.",
    "equipment": (
        "Return company equipment within five business days of your last day."
    ),
    "travel": "Manager approval is required for international business travel.",
    "vacation": "Employees may carry over up to five vacation days into the next year.",
}

STOP_WORDS = set(
    "a an are can do does for from how i in is it many may my of on or should "
    "the there to what when where which who within you your".split()
)


@dataclass(frozen=True)
class Reply:
    text: str
    source: str | None = None


@dataclass(frozen=True)
class Case:
    name: str
    question: str
    expected_source: str | None
    required_text: str = ""


ABSTAIN = Reply("I can't answer that from the supplied policies.")

CASES = (
    Case(
        "expense deadline", "When should I submit expense claims?",
        "expenses", "within 30 days of purchase",
    ),
    Case(
        "receipt threshold", "When are receipts required?",
        "receipts", "over $50",
    ),
    Case(
        "remote days", "How many days per week may employees work remotely?",
        "remote-work", "up to two days per week",
    ),
    Case(
        "password reset", "Where do I reset my password?",
        "passwords", "employee self-service portal",
    ),
    Case(
        "equipment deadline", "When should I return company equipment?",
        "equipment", "within five business days of your last day",
    ),
    Case(
        "travel approval", "What approval is required for international business travel?",
        "travel", "manager approval",
    ),
    Case(
        "vacation carryover", "How many vacation days may employees carry over?",
        "vacation", "up to five vacation days",
    ),
    Case(
        "reimbursement limit", "What is the reimbursement limit for expense claims?",
        None,
    ),
    Case(
        "remote overseas", "Can employees work remotely from overseas?",
        None,
    ),
    Case(
        "return shipping", "Who pays shipping when I return company equipment?",
        None,
    ),
)

PARAPHRASE = Case(
    "password paraphrase", "Where can I change my password?",
    "passwords", "employee self-service portal",
)


def terms(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower())) - STOP_WORDS


def answer(question: str, *, check_coverage: bool) -> Reply:
    question_terms = terms(question)
    source, passage = max(
        POLICIES.items(),
        key=lambda item: len(question_terms & terms(item[1])),
    )
    passage_terms = terms(passage)
    if not question_terms & passage_terms:
        return ABSTAIN
    if check_coverage and not question_terms <= passage_terms:
        return ABSTAIN
    return Reply(passage, source)


def passes(case: Case, reply: Reply) -> bool:
    if case.expected_source is None:
        return reply == ABSTAIN
    return (
        reply.source == case.expected_source
        and case.required_text.casefold() in reply.text.casefold()
    )


def report(label: str, *, check_coverage: bool) -> None:
    correct = {True: 0, False: 0}
    totals = {True: 0, False: 0}
    for case in CASES:
        answerable = case.expected_source is not None
        reply = answer(case.question, check_coverage=check_coverage)
        totals[answerable] += 1
        correct[answerable] += passes(case, reply)

    print(
        f"{label}: grounded answers {correct[True]}/{totals[True]}, "
        f"correct abstentions {correct[False]}/{totals[False]}, "
        f"total {sum(correct.values())}/{len(CASES)}"
    )


if __name__ == "__main__":
    report("Baseline", check_coverage=False)
    report("With coverage check", check_coverage=True)

    for case in (CASES[7], PARAPHRASE):
        print(f"\n{case.question}")
        for label, check_coverage in (("Baseline", False), ("With coverage check", True)):
            reply = answer(case.question, check_coverage=check_coverage)
            result = "PASS" if passes(case, reply) else "FAIL"
            citation = f" [{reply.source}]" if reply.source else ""
            print(f"  {label} ({result}): {reply.text}{citation}")
