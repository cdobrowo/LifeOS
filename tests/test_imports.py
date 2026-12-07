from conftest import ADVIA_CSV, CAPITAL_ONE_CSV

from imports.categorize import is_transfer, normalize_merchant
from imports.detectors import detect_institution
from imports.engine import ImportEngine


def import_both(db, write_csv):
    engine = ImportEngine(db)
    card = engine.process_file(write_csv("card.csv", CAPITAL_ONE_CSV))
    bank = engine.process_file(write_csv("bank.csv", ADVIA_CSV))
    return engine, card, bank


def test_detects_format_from_headers_not_filename(write_csv):
    assert detect_institution(write_csv("whatever.csv", CAPITAL_ONE_CSV)) == "capital_one"
    assert detect_institution(write_csv("download (3).csv", ADVIA_CSV)) == "advia"


def test_import_counts_and_pending_rows(db, write_csv):
    _, card, bank = import_both(db, write_csv)

    assert card.status == "imported"
    assert card.records_imported == 8  # both identical cafe charges kept

    assert bank.records_imported == 5
    assert bank.records_skipped == 1  # the pending row


def test_same_file_twice_is_a_duplicate(db, write_csv):
    engine, _, _ = import_both(db, write_csv)
    again = engine.process_file(write_csv("card.csv", CAPITAL_ONE_CSV))
    assert again.status == "duplicate"


def test_overlapping_statement_only_adds_new_rows(db, write_csv):
    engine, _, _ = import_both(db, write_csv)

    newer = CAPITAL_ONE_CSV.strip() + "\n2026-08-02,2026-08-03,9999,KROGER #455,Grocery,30.00,\n"
    result = engine.process_file(write_csv("card-august.csv", newer))

    assert result.records_imported == 1
    assert result.records_skipped == 8


def test_only_last_four_digits_are_stored(db, write_csv):
    import_both(db, write_csv)

    from database.database import get_connection

    connection = get_connection()
    names = [row["name"] for row in connection.execute("SELECT name FROM account")]
    masks = [row["account_mask"] for row in connection.execute("SELECT account_mask FROM account")]
    connection.close()

    assert "5678" in masks
    assert not any("12345678" in (n or "") for n in names + masks)


def test_bank_balance_history_uses_closing_balance(db, write_csv):
    import_both(db, write_csv)

    from database import finance

    accounts = {a["account_type"]: a for a in finance.get_accounts()}
    assert accounts["Checking"]["balance"] == 3100.00
    assert accounts["Checking"]["balance_date"] == "2026-07-31"


def test_transfer_detection():
    assert is_transfer("CAPITAL ONE MOBILE PYMT", "Payment/Credit")
    assert is_transfer("CAPITAL ONE CRCARDPMT", "")
    assert is_transfer("Transfer to Share 0001", "")
    assert not is_transfer("ELECTRIC CO AUTOPAY", "")
    assert not is_transfer("ONLINE PAYMENT CONSUMERS ENERGY", "")


def test_merchant_names_are_cleaned_up():
    assert normalize_merchant("SQ *CORNER CAFE #12") == "Corner Cafe"
    assert normalize_merchant("KROGER #455") == "Kroger"
    assert normalize_merchant("HERE'S TO YOU OAKLAND CA") == "Here's To You"


def test_unrecognised_file_fails_cleanly(db, write_csv):
    result = ImportEngine(db).process_file(write_csv("notes.csv", "foo,bar\n1,2"))
    assert result.status == "failed"
    assert "Did not recognise" in result.error_message
