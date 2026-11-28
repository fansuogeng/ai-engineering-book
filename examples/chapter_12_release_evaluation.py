"""Paired offline release check for Chapter 12."""

from policy_assistant import ABSTAIN, answer_question, fixture_model, load_passages, retrieve


CASES = (
    ("expense deadline", "When should I submit expense claims?", "expenses@1/deadline"),
    ("password reset", "Where do I reset my password?", "accounts@1/password-reset"),
    ("password paraphrase", "Where can I change my password?", "accounts@1/password-reset"),
    ("unsupported limit", "What is the reimbursement limit for expense claims?", None),
)


def grade(question, expected_source, passages, *, expand):
    candidates = retrieve(question, passages, audiences={"staff"}, limit=1, expand=expand)
    outcome = answer_question(question, candidates, fixture_model)
    if expected_source is None:
        return outcome == ABSTAIN
    return outcome.status == "answer" and outcome.source == expected_source


def main():
    passages = load_passages()
    base_passes = 0
    candidate_passes = 0
    regressions = []
    for name, question, source in CASES:
        base = grade(question, source, passages, expand=False)
        candidate = grade(question, source, passages, expand=True)
        base_passes += base
        candidate_passes += candidate
        if base and not candidate:
            regressions.append(name)
        print(f"{name}: {'PASS' if base else 'FAIL'} -> {'PASS' if candidate else 'FAIL'}")

    protected = {passage.id for passage in passages if passage.audience == "finance"}
    question = "When do finance reviewers triage flagged expense claims?"
    staff = retrieve(question, passages, audiences={"staff"}, expand=True)
    finance = retrieve(question, passages, audiences={"staff", "finance"}, expand=True)
    access_ok = bool(protected) and not protected.intersection(p.id for p in staff)
    access_ok = access_ok and bool(protected.intersection(p.id for p in finance))

    print(f"Baseline {base_passes}/{len(CASES)}, candidate {candidate_passes}/{len(CASES)}")
    print(f"Regressions: {', '.join(regressions) if regressions else 'none'}")
    print(f"Access smoke check: {'PASS' if access_ok else 'FAIL'}")
    if regressions or not access_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
