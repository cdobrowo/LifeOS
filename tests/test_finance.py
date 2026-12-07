from conftest import ADVIA_CSV, CAPITAL_ONE_CSV

from database import finance
from imports.engine import ImportEngine


def load(db, write_csv):
    engine = ImportEngine(db)
    engine.process_file(write_csv("card.csv", CAPITAL_ONE_CSV))
    engine.process_file(write_csv("bank.csv", ADVIA_CSV))


def spending(month="2026-07"):
    start, end = finance.month_bounds(month)
    return {row["category"]: round(row["spending"], 2) for row in finance.get_spending_by_category(start, end)}


def test_categories_from_rules_and_issuer(db, write_csv):
    load(db, write_csv)
    by_category = spending()

    assert by_category["Subscriptions"] == 15.49  # rule beats the card's "Entertainment"
    assert by_category["Restaurants"] == 17.00
    assert by_category["Groceries"] == 62.10
    assert by_category["Shopping"] == 60.00  # the $20 refund nets off
    assert by_category["Fees & Interest"] == 4.12
    assert by_category["Cash & ATM"] == 60.00


def test_transfers_and_investing_are_not_spending(db, write_csv):
    load(db, write_csv)
    by_category = spending()

    assert "Savings & Investing" not in by_category
    assert "Income" not in by_category

    july = finance.get_monthly_cash_flow()[-1]
    assert july["income"] == 2000.00
    assert july["invested"] == 500.00
    # Card payment (both sides) is a transfer, so it shows up nowhere.
    assert round(july["expenses"], 2) == round(sum(by_category.values()), 2)


def test_hand_category_survives_rules_and_rule_learns(db, write_csv):
    load(db, write_csv)

    rows = finance.get_transactions(search="ELECTRIC")
    utilities = next(c["id"] for c in finance.get_categories() if c["name"] == "Utilities")

    finance.set_transaction_category([rows[0]["id"]], utilities)
    finance.reapply_rules()
    assert finance.get_transactions(search="ELECTRIC")[0]["category"] == "Utilities"

    changed = finance.add_rule("Corner Cafe", next(c["id"] for c in finance.get_categories() if c["name"] == "Personal"))
    assert changed == 2
    assert spending().get("Personal") == 17.00


def test_budget_status_and_insights(db, write_csv):
    load(db, write_csv)

    status = {row["category"]: row for row in finance.get_budget_status("2026-07")}
    assert status["Groceries"]["budget"] == 400
    assert round(status["Groceries"]["spent"], 2) == 62.10

    for note in finance.get_insights("2026-07"):
        assert note["tone"] in ("good", "warn", "info")
        assert note["text"]


def test_month_helpers():
    assert finance.month_bounds("2026-12") == ("2026-12-01", "2027-01-01")
    assert finance.shift_month("2026-01", -1) == "2025-12"
    assert finance.shift_month("2026-11", 3) == "2027-02"


def test_goals(db):
    finance.add_goal("Emergency fund", 3000, "2027-06-01", saved=500)
    goal = finance.get_financial_goals()[0]
    finance.add_goal_contribution(goal["id"], 250)

    assert finance.get_financial_goals()[0]["saved"] == 750

    finance.delete_goal(goal["id"])
    assert finance.get_financial_goals() == []
