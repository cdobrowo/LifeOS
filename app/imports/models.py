from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class NormalizedTransaction:
    """
    Standard LifeOS representation of a financial transaction.

    Every institution-specific importer converts its source
    format into this structure before the data reaches SQLite.

    Amount convention:
        positive = money in (paycheck, refund, card payment received)
        negative = money out (purchase, bill, fee)
    """

    transaction_date: date

    amount: float

    transaction_type: str

    description: str

    account_name: str

    institution: str

    category: Optional[str] = None

    is_transfer: bool = False

    source_file: Optional[str] = None

    source_row: Optional[int] = None

    source_id: Optional[str] = None

    # Only the last four digits of an account number are kept.
    account_mask: Optional[str] = None

    account_type: str = "Checking"

    original_category: Optional[str] = None

    # Set when the target LifeOS account is already known (bank sync).
    account_id: Optional[int] = None


@dataclass
class BalanceSnapshot:
    account_name: str
    institution: str
    account_mask: Optional[str]
    account_type: str
    balance_date: date
    balance: float
    account_id: Optional[int] = None


@dataclass
class ParsedFile:
    institution: str
    import_type: str
    transactions: list = field(default_factory=list)
    balances: list = field(default_factory=list)
    rows_read: int = 0
    rows_skipped: int = 0
