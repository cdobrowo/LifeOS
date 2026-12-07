"""
Assisted statement download: which banks to visit and what to tell you
on each one. The browser side lives in app/fetch_statements.py.

You always log in yourself, so LifeOS never sees or stores a password.
The browser keeps its own profile (cookies, "remember this device") in
your user folder, outside the project, so it never goes near git.
"""

import os
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from database.database import get_connection


@dataclass
class Bank:
    key: str
    name: str
    url: str
    instructions: str
    # Downloads that LifeOS recognises as this bank's format.
    institution: str


BANKS = [
    Bank(
        key="capital_one",
        name="Capital One",
        url="https://www.capitalone.com/",
        institution="capital_one",
        instructions=(
            "Sign in, open your credit card, go to its transactions and look for "
            "Download Transactions. Choose CSV and dates from {since} to today."
        ),
    ),
    Bank(
        key="advia",
        name="Advia Credit Union",
        url="https://www.adviacu.org/",
        institution="advia",
        instructions=(
            "Sign in to online banking. Open Checking, find History / Export and download CSV "
            "from {since} to today. Then do the same for your Savings (share) account."
        ),
    ),
]


def profile_dir() -> Path:
    """The downloader's own browser profile, kept out of the project folder."""

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    path = Path(base) / "LifeOS" / "bank-browser-chrome"
    path.mkdir(parents=True, exist_ok=True)
    return path


def since_date(institution: str) -> date:
    """Where the next download should start: a week before the newest transaction we have."""

    connection = get_connection()

    try:
        newest = connection.execute(
            """
            SELECT MAX(t.transaction_date)
            FROM financial_transaction t
            JOIN account a ON a.id = t.account_id
            WHERE a.institution = ?
            """,
            (institution,),
        ).fetchone()[0]

    finally:
        connection.close()

    if newest:
        return date.fromisoformat(newest) - timedelta(days=7)

    return date.today() - timedelta(days=365)


def instructions_for(bank: Bank) -> str:
    since = since_date(bank.institution)
    return bank.instructions.format(since=f"{since:%b} {since.day}, {since.year}")


def safe_filename(bank_key: str, suggested: str, stamp: str) -> str:
    name = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in (suggested or "download.csv"))
    return f"{bank_key}-{stamp}-{name}"
