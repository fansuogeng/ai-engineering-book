"""Exercise supported, unsupported, empty and unavailable outcomes."""

from policy_assistant import answer_question, fixture_model, load_passages, retrieve


def unavailable(_messages):
    raise TimeoutError("Fictional model timeout")


def main():
    passages = load_passages()
    cases = (
        ("deadline", "When should I submit expense claims?", fixture_model),
        ("unsupported limit", "What is the reimbursement limit for expense claims?", fixture_model),
        ("no candidates", "ZXZQ NPUK", fixture_model),
        ("dependency timeout", "When should I submit expense claims?", unavailable),
    )
    for label, question, generate in cases:
        selected = retrieve(question, passages, audiences={"staff"})
        result = answer_question(question, selected, generate)
        print(f"{label}: {result.status} ({len(selected)} candidates)")


if __name__ == "__main__":
    main()
