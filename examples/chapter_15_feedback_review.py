"""Inspect two feedback queues using fictional, content-free request data."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class Request:
    ref: str
    outcome: str
    task: str


@dataclass(frozen=True)
class Feedback:
    ref: str
    vote: str
    reason: str | None = None


# One row per eligible request in a fictional release. The groupings make it
# easy to count the sampling frame by hand.
REQUESTS = (
    Request("d01", "answer", "expenses"),
    Request("d02", "answer", "expenses"),
    Request("d03", "answer", "accounts"),
    Request("d04", "answer", "equipment"),
    Request("d05", "answer", "expenses"),
    Request("d06", "answer", "expenses"),
    Request("d07", "answer", "travel"),
    Request("d08", "answer", "accounts"),
    Request("d09", "answer", "equipment"),
    Request("d10", "answer", "expenses"),
    Request("d11", "answer", "travel"),
    Request("d12", "answer", "expenses"),
    Request("d13", "abstain", "expenses"),
    Request("d14", "abstain", "accounts"),
    Request("d15", "abstain", "equipment"),
    Request("d16", "abstain", "expenses"),
    Request("d17", "abstain", "accounts"),
    Request("d18", "abstain", "travel"),
    Request("d19", "unavailable", "accounts"),
    Request("d20", "unavailable", "expenses"),
    Request("d21", "unavailable", "training"),
    Request("d22", "unavailable", "expenses"),
)

# Latest vote per request. A possible disclosure is an allegation to route
# privately, never a conclusion that a disclosure took place.
FEEDBACK = (
    Feedback("d01", "helpful"),
    Feedback("d02", "needs_review", "wrong_rule"),
    Feedback("d05", "needs_review", "wrong_rule"),
    Feedback("d07", "needs_review", "unclear"),
    Feedback("d09", "helpful"),
    Feedback("d13", "helpful"),
    Feedback("d14", "needs_review", "missing_answer"),
    Feedback("d16", "needs_review", "possible_disclosure"),
    Feedback("d20", "needs_review", "load_error"),
)

# Simulated human findings, independent of the button. These values are baked
# into the exercise to make the code runnable without a human or a model.
POTENTIAL_PROBLEMS = {"d02", "d06", "d10", "d14", "d17", "d19", "d20", "d22"}
MISSING_EVIDENCE = {"d11", "d18"}


def fixture_review(ref):
    if ref in MISSING_EVIDENCE:
        return "unreviewable"
    return "problem" if ref in POTENTIAL_PROBLEMS else "acceptable"


def diagnostic_queue(feedback, requests_by_ref):
    severity = {
        "possible_disclosure": 0,
        "wrong_rule": 1,
        "missing_answer": 2,
        "load_error": 3,
        "unclear": 4,
    }
    seen = set()
    queue = []
    for item in feedback:
        if item.ref not in requests_by_ref or item.ref in seen:
            raise ValueError("Feedback must reference a unique, eligible request")
        seen.add(item.ref)
        if item.vote == "helpful" and item.reason is None:
            continue
        if item.vote != "needs_review" or item.reason not in severity:
            raise ValueError("Unexpected feedback category")
        queue.append(item)
    return sorted(queue, key=lambda item: (severity[item.reason], item.ref))


def sample_by_outcome(requests, *, per_outcome, seed):
    if per_outcome < 1:
        raise ValueError("Draw at least one request per outcome")
    groups = defaultdict(list)
    seen = set()
    for request in requests:
        if request.ref in seen:
            raise ValueError("A request can enter the sampling frame only once")
        seen.add(request.ref)
        groups[request.outcome].append(request)
    rng = Random(seed)
    for outcome, group in sorted(groups.items()):
        ordered = sorted(group, key=lambda request: request.ref)
        sample = rng.sample(ordered, k=min(per_outcome, len(ordered)))
        yield outcome, len(ordered), sorted(sample, key=lambda request: request.ref)


def summarize_draw(draw, review):
    total_requests = 0
    low_total = 0.0
    high_total = 0.0
    allowed = {"acceptable", "problem", "unreviewable"}
    for outcome, size, sample in draw:
        results = Counter(review(request.ref) for request in sample)
        if results.keys() - allowed:
            raise ValueError("Unexpected review judgment")
        low_total += size * results["problem"] / len(sample)
        high_total += size * (results["problem"] + results["unreviewable"]) / len(sample)
        total_requests += size
        refs = ", ".join(request.ref for request in sample)
        print(f"{outcome}: population {size}, sample [{refs}]")
        print(
            f"  acceptable {results['acceptable']}, problem {results['problem']}, "
            f"unreviewable {results['unreviewable']}"
        )
    if total_requests == 0:
        raise ValueError("The sampling frame is empty")
    return low_total / total_requests, high_total / total_requests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-outcome", type=int, default=4)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    if args.per_outcome < 1:
        parser.error("--per-outcome must be at least 1")

    requests_by_ref = {request.ref: request for request in REQUESTS}
    queue = diagnostic_queue(FEEDBACK, requests_by_ref)
    print(f"Feedback received: {len(FEEDBACK)}/{len(REQUESTS)} eligible requests")
    print(f"Needs review among rated requests: {len(queue)}/{len(FEEDBACK)}")
    print("Diagnostic queue")
    for item in queue:
        access = " (restricted route)" if item.reason == "possible_disclosure" else ""
        print(f"  {item.ref} {requests_by_ref[item.ref].task}: {item.reason}{access}")

    print("Sample drawn independently of votes")
    draw = sample_by_outcome(REQUESTS, per_outcome=args.per_outcome, seed=args.seed)
    low, high = summarize_draw(draw, fixture_review)
    print(f"Weighted problem scenarios: {low:.1%} to {high:.1%}")
    print("The range reflects missing judgments, not sampling uncertainty.")


if __name__ == "__main__":
    main()
