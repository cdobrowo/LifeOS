import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))


@pytest.fixture
def db(tmp_path, monkeypatch):
    """A fresh, empty LifeOS database for each test."""

    import database.database as database

    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "lifeos.db")
    database.initialize_database()

    from imports.schedule import initialize_default_schedules

    initialize_default_schedules()
    return tmp_path


@pytest.fixture
def write_csv(tmp_path):
    def write(name, text):
        path = tmp_path / name
        path.write_text(text.strip() + "\n", encoding="utf-8")
        return path

    return write


# Made-up statements in the same column layout as the real exports.

CAPITAL_ONE_CSV = """
Transaction Date,Posted Date,Card No.,Description,Category,Debit,Credit
2026-07-28,2026-07-29,9999,NETFLIX.COM,Entertainment,15.49,
2026-07-20,2026-07-21,9999,SQ *CORNER CAFE #12,Dining,8.50,
2026-07-20,2026-07-21,9999,SQ *CORNER CAFE #12,Dining,8.50,
2026-07-15,2026-07-16,9999,CAPITAL ONE MOBILE PYMT,Payment/Credit,,250.00
2026-07-10,2026-07-11,9999,KROGER #455,Grocery,62.10,
2026-07-05,2026-07-06,9999,RETURN: SHOE STORE,Merchandise,,20.00
2026-07-04,2026-07-05,9999,SHOE STORE,Merchandise,80.00,
2026-07-01,2026-07-02,9999,INTEREST CHARGE:PURCHASES,Fee/Interest Charge,4.12,
"""

ADVIA_CSV = """
Account Number,Post Date,Check,Description,Debit,Credit,Status,Balance,Classification
000012345678,7/31/2026,,PAYROLL ACME CORP,,2000.00,Posted,3100.00,Paycheck
000012345678,7/30/2026,,PENDING COFFEE,4.00,,Pending,1100.00,
000012345678,7/15/2026,,CAPITAL ONE CRCARDPMT,250.00,,Posted,1100.00,Transfer
000012345678,7/12/2026,,ATM Withdrawal,60.00,,Posted,1350.00,Cash
000012345678,7/10/2026,,WEBULL FINANCIAL,500.00,,Posted,1410.00,Financial
000012345678,7/02/2026,,ELECTRIC CO AUTOPAY,90.00,,Posted,1910.00,
"""
