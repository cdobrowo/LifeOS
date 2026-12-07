import base64
import io
import json
from datetime import datetime, timedelta, timezone

import pytest
from conftest import ADVIA_CSV, CAPITAL_ONE_CSV

from database import finance
from imports import folder_watch, simplefin
from imports.engine import ImportEngine


# ============================================================
# Watched folder
# ============================================================

def test_folder_import_takes_statements_and_leaves_other_files(db, tmp_path):
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    (downloads / "Transactions (1).csv").write_text(CAPITAL_ONE_CSV.strip(), encoding="utf-8")
    (downloads / "export.csv").write_text(ADVIA_CSV.strip(), encoding="utf-8")
    (downloads / "grades.csv").write_text("date,description,amount\n2026-01-01,quiz,10\n", encoding="utf-8")
    (downloads / "photo.jpg").write_bytes(b"not a statement")

    engine = ImportEngine(tmp_path)
    results = folder_watch.import_folder(downloads, move_files=True, engine=engine)

    assert sorted(r.file_name for r in results) == ["Transactions (1).csv", "export.csv"]
    assert sorted(p.name for p in downloads.iterdir()) == ["grades.csv", "photo.jpg"]
    assert sorted(p.name for p in engine.processed_dir.iterdir()) == ["Transactions (1).csv", "export.csv"]
    assert "13 new transactions from Downloads" in folder_watch.summarize(results, "Downloads")


def test_folder_import_can_leave_files_in_place(db, tmp_path):
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    (downloads / "card.csv").write_text(CAPITAL_ONE_CSV.strip(), encoding="utf-8")

    engine = ImportEngine(tmp_path)
    folder_watch.import_folder(downloads, move_files=False, engine=engine)
    again = folder_watch.import_folder(downloads, move_files=False, engine=engine)

    assert (downloads / "card.csv").exists()
    assert again[0].status == "duplicate"
    assert folder_watch.summarize(again, "Downloads") == ""


def test_missing_folder_is_harmless(db, tmp_path):
    assert folder_watch.import_folder(tmp_path / "nope", engine=ImportEngine(tmp_path)) == []


# ============================================================
# SimpleFIN
# ============================================================

class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def ts(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())


def document(transactions, balance="-300.00", account_id="ACT-1", name="Quicksilver (9999)"):
    return {
        "errors": [],
        "accounts": [
            {
                "org": {"name": "Capital One", "domain": "capitalone.com"},
                "id": account_id,
                "name": name,
                "currency": "USD",
                "balance": balance,
                "balance-date": ts("2026-07-31"),
                "transactions": transactions,
            }
        ],
    }


def txn(txn_id, day, amount, description, pending=False):
    return {"id": txn_id, "posted": ts(day), "amount": amount, "description": description, "pending": pending}


def test_claim_token_posts_to_decoded_url():
    seen = {}

    def opener(request):
        seen["url"], seen["method"] = request.full_url, request.get_method()
        return FakeResponse(b"https://user:secret@bridge.example/simplefin")

    token = base64.b64encode(b"https://bridge.example/claim/abc").decode()
    assert simplefin.claim_access_url(token, opener=opener) == "https://user:secret@bridge.example/simplefin"
    assert seen == {"url": "https://bridge.example/claim/abc", "method": "POST"}


def test_bad_tokens_are_rejected():
    with pytest.raises(simplefin.SimpleFINError):
        simplefin.claim_access_url("not base64 at all!", opener=None)

    with pytest.raises(simplefin.SimpleFINError):
        simplefin.claim_access_url(base64.b64encode(b"http://insecure.example").decode(), opener=None)


def test_fetch_sends_basic_auth_without_credentials_in_url():
    seen = {}

    def opener(request):
        seen["url"] = request.full_url
        seen["auth"] = request.get_header("Authorization")
        return FakeResponse(json.dumps({"accounts": []}).encode())

    simplefin.fetch_accounts("https://user:secret@bridge.example/simplefin", opener=opener)

    assert seen["url"] == "https://bridge.example/simplefin/accounts"
    assert base64.b64decode(seen["auth"].split()[1]) == b"user:secret"


def test_new_accounts_wait_for_a_decision(db):
    doc = document([txn("T1", "2026-07-20", "-12.00", "COFFEE")])
    result = simplefin.sync("https://x:y@bridge.example/s", fetch=lambda url, start: doc)

    assert result.new_accounts == ["Quicksilver (9999)"]
    assert result.imported == 0
    assert finance.get_transaction_count() == 0


def test_linked_account_imports_and_dedupes_against_csv(db, write_csv):
    # The card was already imported by CSV...
    ImportEngine(db).process_file(write_csv("card.csv", CAPITAL_ONE_CSV))
    before = finance.get_transaction_count()

    doc = document([
        # same Kroger purchase as the CSV, posted a day later
        txn("T1", "2026-07-11", "-62.10", "KROGER 455"),
        # genuinely new purchase
        txn("T2", "2026-08-01", "-9.99", "SPOTIFY"),
        txn("T3", "2026-08-02", "-5.00", "PENDING THING", pending=True),
    ])
    fetch = lambda url, start: doc
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)

    accounts = simplefin.get_simplefin_accounts()
    existing = [dict(a, account_mask="9999") for a in finance.get_accounts()]
    suggestion = simplefin.suggest_link(accounts[0], existing)
    assert suggestion == existing[0]["id"]

    simplefin.set_link(accounts[0]["sf_id"], suggestion)
    first = simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)
    second = simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)

    assert first.imported == 1  # only Spotify
    assert second.imported == 0
    assert finance.get_transaction_count() == before + 1

    # A later CSV covering the same days must not duplicate Spotify either.
    later = CAPITAL_ONE_CSV.strip() + "\n2026-08-01,2026-08-02,9999,SPOTIFY USA,Entertainment,9.99,\n"
    ImportEngine(db).process_file(write_csv("card-aug.csv", later))
    assert finance.get_transaction_count() == before + 1


def test_new_account_choice_creates_account_with_balance(db):
    doc = document([txn("T1", "2026-07-20", "-12.00", "COFFEE")], balance="-300.00")
    fetch = lambda url, start: doc
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)

    simplefin.set_link("ACT-1", "new")
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)

    account = finance.get_accounts()[0]
    assert account["account_type"] == "Credit Card"
    assert finance.get_financial_overview()["liabilities"] == 300.00


def test_ignored_accounts_are_never_imported(db):
    doc = document([txn("T1", "2026-07-20", "-12.00", "COFFEE")])
    fetch = lambda url, start: doc
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)
    simplefin.set_link("ACT-1", "ignore")
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)

    assert finance.get_transaction_count() == 0


def test_sync_window_and_throttle(db):
    starts = []
    fetch = lambda url, start: starts.append(start) or {"accounts": []}

    assert simplefin.sync_due()
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)
    simplefin.sync("https://x:y@bridge.example/s", fetch=fetch)

    today = datetime.now().date()
    assert starts[0] == today - timedelta(days=simplefin.FIRST_SYNC_DAYS)
    assert starts[1] == today - timedelta(days=simplefin.OVERLAP_DAYS)
    assert not simplefin.sync_due()


def test_account_type_guesses():
    assert simplefin.guess_account_type("Quicksilver", -10) == "Credit Card"
    assert simplefin.guess_account_type("Share Savings", 100) == "Savings"
    assert simplefin.guess_account_type("Roth IRA", 100) == "Roth IRA"
    assert simplefin.guess_account_type("Everyday Checking", 100) == "Checking"
