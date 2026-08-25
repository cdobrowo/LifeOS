from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class NormalizedTransaction:
    """
    Standard LifeOS representation of a financial transaction.

    Every institution-specific importer converts its source
    format into this structure before the data reaches SQLite.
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