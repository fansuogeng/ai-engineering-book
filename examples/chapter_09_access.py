"""Contrast allowed and denied document and claim lookups."""

from expense_tools import lookup_expense_claim
from policy_assistant import load_passages, retrieve


def main():
    question = "When do finance reviewers triage flagged expense claims?"
    passages = load_passages()
    for audiences in ({"staff"}, {"staff", "finance"}):
        result = retrieve(question, passages, audiences=audiences)
        finance_visible = any(p.audience == "finance" for p in result)
        print(f"{'+'.join(sorted(audiences))}: finance passage visible={finance_visible}")
    for employee in ("employee-alex", "employee-blair"):
        result = lookup_expense_claim("EXP-1042", employee_id=employee)
        print(f"{employee}: {result['status']}")


if __name__ == "__main__":
    main()
