"""
Shared helpers for CSV statement importers.
"""

import csv
import html
import hashlib
from collections import Counter
from datetime import date, datetime
from pathlib import Path


DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y", "%Y/%m/%d")


def read_csv(file_path: Path):
    """Return (headers, rows as dicts). Tries UTF-8 first, then Windows-1252."""

    for encoding in ("utf-8-sig", "cp1252"):
        try:
            with open(file_path, newline="", encoding=encoding) as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)
                headers = [h.strip() for h in (reader.fieldnames or [])]

            clean_rows = [
                {
                    k.strip(): html.unescape((v or "").strip())
                    for k, v in row.items()
                    # Rows with more cells than headers put the spill-over
                    # under a None key; it is ignored.
                    if k is not None and not isinstance(v, list)
                }
                for row in rows
            ]
            return headers, clean_rows

        except UnicodeDecodeError:
            continue

    raise ValueError(f"Could not read {file_path.name} as text.")


def read_headers(file_path: Path):
    return read_csv(file_path)[0]


def parse_date(text: str) -> date:
    text = (text or "").strip()

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue

    raise ValueError(f"Unrecognised date: {text!r}")


def parse_amount(text: str) -> float:
    """'$1,234.50' -> 1234.5, '(12.00)' -> -12.0, '' -> 0."""

    text = (text or "").strip().replace("$", "").replace(",", "")

    if not text:
        return 0.0

    negative = text.startswith("(") and text.endswith(")")
    value = float(text.strip("()"))
    return -value if negative else value


def mask(account_number: str) -> str:
    digits = "".join(ch for ch in (account_number or "") if ch.isalnum())
    return digits[-4:] if digits else ""


class SourceIds:
    """
    Gives each transaction a stable id so re-importing an overlapping
    statement does not create duplicates. Identical rows within one file
    (two $5 coffees on the same day) are told apart by their position.
    """

    def __init__(self):
        self.seen = Counter()

    def make(self, account_key: str, when: date, amount: float, description: str) -> str:
        key = f"{account_key}|{when.isoformat()}|{amount:.2f}|{description.upper()}"
        self.seen[key] += 1
        return hashlib.sha1(f"{key}|{self.seen[key]}".encode("utf-8")).hexdigest()


def normalized_headers(headers):
    return {h.strip().lower() for h in headers}
