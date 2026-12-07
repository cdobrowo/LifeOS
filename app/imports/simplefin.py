"""
Automatic bank sync through SimpleFIN Bridge (https://bridge.simplefin.org).

How it works:
  1. You connect your banks on the SimpleFIN Bridge website (not in LifeOS)
     and create a one-time "setup token".
  2. LifeOS swaps that token for a read-only access URL. The URL can only
     read balances and transactions; it cannot move money. It is stored in
     the operating system's credential store (Windows Credential Manager),
     never in the project folder or the database.
  3. Each sync downloads recent transactions for the accounts you chose to
     import and stores them like a CSV import.

New SimpleFIN accounts are never imported until you say where they go:
into a new LifeOS account, into an existing one (e.g. the card you already
import by CSV, in which case transactions you already have are matched
rather than duplicated), or nowhere.
"""

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

from database.database import get_connection, get_setting, set_setting
from imports.models import BalanceSnapshot, NormalizedTransaction, ParsedFile


KEYRING_SERVICE = "LifeOS SimpleFIN"
KEYRING_USER = "access-url"

# SimpleFIN Bridge asks clients not to poll constantly; syncing at start-up
# is skipped if the last sync was more recent than this.
AUTO_SYNC_INTERVAL = timedelta(hours=6)

# How far back the first sync reaches, and how much each later sync
# overlaps the previous one (banks post late transactions).
FIRST_SYNC_DAYS = 90
OVERLAP_DAYS = 10


class SimpleFINError(Exception):
    pass


# ============================================================
# CREDENTIALS
# ============================================================

def _keyring():
    import keyring

    return keyring


def load_access_url():
    try:
        return _keyring().get_password(KEYRING_SERVICE, KEYRING_USER)
    except Exception:
        return None


def save_access_url(url: str):
    _keyring().set_password(KEYRING_SERVICE, KEYRING_USER, url)


def forget_access_url():
    try:
        _keyring().delete_password(KEYRING_SERVICE, KEYRING_USER)
    except Exception:
        pass


def is_connected() -> bool:
    return bool(load_access_url())


# ============================================================
# PROTOCOL
# ============================================================

def _open(request, timeout=60):
    return urllib.request.urlopen(request, timeout=timeout)


def claim_access_url(setup_token: str, opener=_open) -> str:
    """Exchange a one-time setup token for the long-lived access URL."""

    try:
        claim_url = base64.b64decode(setup_token.strip(), validate=True).decode("utf-8").strip()
    except Exception:
        raise SimpleFINError("That doesn't look like a SimpleFIN setup token. Copy the whole token and try again.")

    if not claim_url.startswith("https://"):
        raise SimpleFINError("That setup token does not point to a secure (https) address.")

    request = urllib.request.Request(claim_url, data=b"", method="POST")

    try:
        with opener(request) as response:
            access_url = response.read().decode("utf-8").strip()
    except urllib.error.HTTPError as error:
        if error.code == 403:
            raise SimpleFINError("SimpleFIN refused the token. Setup tokens work only once; create a new one.")
        raise SimpleFINError(f"SimpleFIN answered with an error ({error.code}).")
    except urllib.error.URLError as error:
        raise SimpleFINError(f"Could not reach SimpleFIN: {error.reason}")

    if not access_url.startswith("https://"):
        raise SimpleFINError("SimpleFIN returned an unexpected answer.")

    return access_url


def fetch_accounts(access_url: str, start: date = None, balances_only: bool = False, opener=_open) -> dict:
    """GET /accounts. Returns the decoded JSON document."""

    parts = urllib.parse.urlsplit(access_url)
    username = urllib.parse.unquote(parts.username or "")
    password = urllib.parse.unquote(parts.password or "")
    host = parts.hostname + (f":{parts.port}" if parts.port else "")
    base = urllib.parse.urlunsplit((parts.scheme, host, parts.path.rstrip("/"), "", ""))

    params = {}

    if start:
        params["start-date"] = int(datetime(start.year, start.month, start.day, tzinfo=timezone.utc).timestamp())

    if balances_only:
        params["balances-only"] = "1"

    url = f"{base}/accounts" + (f"?{urllib.parse.urlencode(params)}" if params else "")
    request = urllib.request.Request(url)
    token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    request.add_header("Authorization", f"Basic {token}")

    try:
        with opener(request) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise SimpleFINError("SimpleFIN no longer accepts LifeOS's access. Disconnect and connect again with a new setup token.")
        raise SimpleFINError(f"SimpleFIN answered with an error ({error.code}).")
    except urllib.error.URLError as error:
        raise SimpleFINError(f"Could not reach SimpleFIN: {error.reason}")


def _errors(document: dict):
    errors = list(document.get("errors") or [])

    for item in document.get("errlist") or []:
        errors.append(item.get("msg") or str(item))

    return [str(e) for e in errors]


def _day(timestamp) -> date:
    return datetime.fromtimestamp(int(timestamp), tz=timezone.utc).date()


def guess_account_type(name: str, balance: float) -> str:
    text = (name or "").lower()

    for words, kind in (
        (("401k", "401(k)"), "401(k)"),
        (("403b", "403(b)"), "403(b)"),
        (("roth",), "Roth IRA"),
        (("ira",), "Traditional IRA"),
        (("brokerage", "individual", "invest"), "Brokerage"),
        (("mortgage",), "Mortgage"),
        (("student",), "Student Loan"),
        (("auto loan", "car loan"), "Auto Loan"),
        (("credit", "card", "visa", "mastercard", "amex", "quicksilver", "venture", "savor"), "Credit Card"),
        (("saving", "share"), "Savings"),
        (("checking", "draft"), "Checking"),
    ):
        if any(word in text for word in words):
            return kind

    return "Credit Card" if balance < 0 else "Checking"


# ============================================================
# ACCOUNT LINKS
# ============================================================

def get_simplefin_accounts():
    connection = get_connection()

    try:
        return [
            dict(row) for row in connection.execute(
                """
                SELECT s.sf_id, s.org, s.name, s.status, s.balance, s.account_id,
                       a.name AS linked_name
                FROM simplefin_account s
                LEFT JOIN account a ON a.id = s.account_id
                ORDER BY s.status, s.org, s.name
                """
            )
        ]

    finally:
        connection.close()


def suggest_link(sf_account: dict, accounts) -> int | None:
    """Pick the existing account whose last four digits appear in the SimpleFIN name."""

    name = sf_account["name"] or ""

    for account in accounts:
        mask = (account.get("account_mask") or "")[-4:]

        if mask.isdigit() and mask in name:
            return account["id"]

    return None


def set_link(sf_id: str, choice):
    """
    choice: an existing account id, "new" to create a LifeOS account, or
    "ignore" to never import this account.
    """

    from database import finance

    connection = get_connection()

    try:
        row = connection.execute("SELECT * FROM simplefin_account WHERE sf_id = ?", (sf_id,)).fetchone()

        if row is None:
            return

        if choice == "ignore":
            connection.execute("UPDATE simplefin_account SET status = 'ignored', account_id = NULL WHERE sf_id = ?", (sf_id,))
            connection.commit()
            return

    finally:
        connection.close()

    if choice == "new":
        name = f"{row['org']} {row['name']}".strip() if row["org"] and row["org"] not in row["name"] else row["name"]
        account_id = finance.add_account(name, guess_account_type(row["name"], row["balance"] or 0), "simplefin")
    else:
        account_id = int(choice)

    connection = get_connection()

    try:
        connection.execute(
            "UPDATE simplefin_account SET status = 'linked', account_id = ? WHERE sf_id = ?",
            (account_id, sf_id),
        )
        connection.commit()

    finally:
        connection.close()


def disconnect():
    """Forget the access URL and the account list. Imported transactions stay."""

    forget_access_url()

    connection = get_connection()

    try:
        connection.execute("DELETE FROM simplefin_account")
        connection.commit()

    finally:
        connection.close()

    set_setting("simplefin_last_sync", "")


# ============================================================
# SYNC
# ============================================================

@dataclass
class SyncResult:
    imported: int = 0
    matched: int = 0
    new_accounts: list = field(default_factory=list)
    errors: list = field(default_factory=list)

    def summary(self) -> str:
        parts = []

        if self.imported:
            parts.append(f"{self.imported} new transaction{'s' if self.imported != 1 else ''} from your bank connection")

        if self.new_accounts:
            parts.append(f"{len(self.new_accounts)} new bank account{'s' if len(self.new_accounts) != 1 else ''} found: "
                         f"choose where {'they go' if len(self.new_accounts) != 1 else 'it goes'} on the Imports page")

        if self.errors:
            parts.append("SimpleFIN says: " + "; ".join(self.errors[:2]))

        return ". ".join(parts)


def last_sync():
    value = get_setting("simplefin_last_sync", "")
    return datetime.fromisoformat(value) if value else None


def sync_due() -> bool:
    previous = last_sync()
    return previous is None or datetime.now() - previous >= AUTO_SYNC_INTERVAL


def _register_accounts(document: dict):
    """Record every account SimpleFIN reports. Returns the newly seen ones."""

    connection = get_connection()
    new = []

    try:
        for account in document.get("accounts") or []:
            org = account.get("org") or {}
            org_name = org.get("name") or org.get("domain") or ""
            balance = float(account.get("balance") or 0)

            existing = connection.execute(
                "SELECT status FROM simplefin_account WHERE sf_id = ?", (account["id"],)
            ).fetchone()

            if existing is None:
                connection.execute(
                    """
                    INSERT INTO simplefin_account (sf_id, org, name, status, balance, last_seen)
                    VALUES (?, ?, ?, 'pending', ?, CURRENT_TIMESTAMP)
                    """,
                    (account["id"], org_name, account.get("name") or "Account", balance),
                )
                new.append(account.get("name") or account["id"])
            else:
                connection.execute(
                    """
                    UPDATE simplefin_account
                    SET org = ?, name = ?, balance = ?, last_seen = CURRENT_TIMESTAMP
                    WHERE sf_id = ?
                    """,
                    (org_name, account.get("name") or "Account", balance, account["id"]),
                )

        connection.commit()
        return new

    finally:
        connection.close()


def _links():
    connection = get_connection()

    try:
        return {
            row["sf_id"]: dict(row)
            for row in connection.execute(
                """
                SELECT s.sf_id, s.account_id, a.name, a.account_type, a.institution, a.account_mask
                FROM simplefin_account s
                JOIN account a ON a.id = s.account_id
                WHERE s.status = 'linked'
                """
            )
        }

    finally:
        connection.close()


def to_parsed(document: dict, links: dict) -> ParsedFile:
    """Turn a SimpleFIN /accounts document into LifeOS transactions for linked accounts."""

    parsed = ParsedFile("simplefin", "sync")

    for account in document.get("accounts") or []:
        link = links.get(account["id"])

        if link is None:
            continue

        for txn in account.get("transactions") or []:
            parsed.rows_read += 1

            if txn.get("pending"):
                parsed.rows_skipped += 1
                continue

            amount = float(txn["amount"])
            description = txn.get("description") or txn.get("payee") or txn.get("memo") or ""

            parsed.transactions.append(
                NormalizedTransaction(
                    transaction_date=_day(txn.get("transacted_at") or txn["posted"]),
                    amount=amount,
                    transaction_type="credit" if amount > 0 else "debit",
                    description=description,
                    account_name=link["name"],
                    institution=link["institution"],
                    account_mask=link["account_mask"],
                    account_type=link["account_type"],
                    source_id=f"sf:{account['id']}:{txn['id']}",
                    source_file="SimpleFIN",
                    account_id=link["account_id"],
                )
            )

        if account.get("balance-date") is not None and account.get("balance") is not None:
            parsed.balances.append(
                BalanceSnapshot(
                    account_name=link["name"],
                    institution=link["institution"],
                    account_mask=link["account_mask"],
                    account_type=link["account_type"],
                    balance_date=_day(account["balance-date"]),
                    balance=float(account["balance"]),
                    account_id=link["account_id"],
                )
            )

    return parsed


def sync(access_url: str = None, fetch=fetch_accounts, engine=None) -> SyncResult:
    access_url = access_url or load_access_url()

    if not access_url:
        raise SimpleFINError("Not connected to SimpleFIN.")

    previous = last_sync()
    today = date.today()
    start = today - timedelta(days=FIRST_SYNC_DAYS)

    if previous:
        start = max(start, previous.date() - timedelta(days=OVERLAP_DAYS))

    document = fetch(access_url, start)
    result = SyncResult(errors=_errors(document))
    result.new_accounts = _register_accounts(document)

    parsed = to_parsed(document, _links())

    if parsed.transactions or parsed.balances:
        from imports.engine import ImportEngine

        engine = engine or ImportEngine()
        stored = engine.store_parsed(parsed, f"SimpleFIN sync {datetime.now():%Y-%m-%d %H:%M}")
        result.imported = stored.records_imported
        result.matched = stored.records_skipped

    set_setting("simplefin_last_sync", datetime.now().isoformat(timespec="seconds"))
    return result
