"""Needs vs. wants: sorting purchases, merchant-wide answers and undo (made-up data)."""

from conftest import CAPITAL_ONE_CSV

from database import finance
from imports.engine import ImportEngine


def load(db, write_csv):
    ImportEngine(db).process_file(write_csv("card.csv", CAPITAL_ONE_CSV))


def cards():
    return finance.get_unsorted_spending(limit=50)


def test_only_real_purchases_become_cards(db, write_csv):
    load(db, write_csv)
    merchants = [c["merchant"] for c in cards()]

    # The card payment and the refund are not purchases to judge.
    assert not any("PYMT" in m for m in merchants)
    assert len(merchants) == finance.count_unsorted_spending() == 6
    assert cards()[0]["transaction_date"] == "2026-07-28"  # newest first


def test_answer_one_then_undo(db, write_csv):
    load(db, write_csv)
    card = cards()[0]

    record = finance.set_necessity([card["id"]], "want")
    assert finance.count_unsorted_spending() == 5
    assert finance.count_sorted_spending() == 1

    finance.undo_necessity(record)
    assert finance.count_unsorted_spending() == 6
    assert finance.count_sorted_spending() == 0


def test_same_merchant_answer_covers_others_and_future_imports(db, write_csv):
    load(db, write_csv)
    cafe = next(c for c in cards() if "Corner Cafe" in c["merchant"])
    assert cafe["same_merchant"] == 1

    record = finance.set_necessity([cafe["id"]], "want", whole_merchant=cafe["merchant"])
    assert record["count"] == 2
    assert not any("Corner Cafe" in c["merchant"] for c in cards())

    # A later statement with another cafe visit is filed automatically.
    later = CAPITAL_ONE_CSV.replace("2026-07-20,2026-07-21,9999,SQ *CORNER CAFE #12,Dining,8.50,",
                                    "2026-08-02,2026-08-03,9999,SQ *CORNER CAFE #12,Dining,9.25,", 1)
    ImportEngine(db).process_file(write_csv("card-aug.csv", later))
    assert not any("Corner Cafe" in c["merchant"] for c in cards())

    # Undo puts the two back and forgets the rule.
    finance.undo_necessity(record)
    assert sum("Corner Cafe" in c["merchant"] for c in cards()) == 2
    ImportEngine(db).process_file(write_csv("card-sep.csv", later.replace("2026-08-02", "2026-09-02")))
    assert sum("Corner Cafe" in c["merchant"] for c in cards()) == 3


def test_needs_and_wants_summary(db, write_csv):
    load(db, write_csv)
    by_merchant = {c["merchant"]: c for c in cards()}
    kroger = next(c for m, c in by_merchant.items() if "Kroger" in m)
    netflix = next(c for m, c in by_merchant.items() if "Netflix" in m)

    finance.set_necessity([kroger["id"]], "need")
    finance.set_necessity([netflix["id"]], "want")

    start, end = finance.month_bounds("2026-07")
    split = finance.get_necessity_summary(start, end)

    assert round(split["need"], 2) == 62.10
    assert round(split["want"], 2) == 15.49
    assert finance.get_top_wants(start, end)[0]["merchant"] == netflix["merchant"]
