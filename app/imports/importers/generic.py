from pathlib import Path

from imports.importers.base import SourceIds, parse_amount, parse_date, read_csv
from imports.models import NormalizedTransaction, ParsedFile


DATE_COLUMNS = ("transaction date", "date", "posted date", "post date", "posting date", "trans. date")
DESCRIPTION_COLUMNS = ("description", "merchant", "payee", "name", "memo", "details")
AMOUNT_COLUMNS = ("amount", "transaction amount")
DEBIT_COLUMNS = ("debit", "withdrawal", "withdrawals", "debit amount")
CREDIT_COLUMNS = ("credit", "deposit", "deposits", "credit amount")
CATEGORY_COLUMNS = ("category", "classification", "type")


def _find(headers, candidates):
    lookup = {h.strip().lower(): h for h in headers}

    for candidate in candidates:
        if candidate in lookup:
            return lookup[candidate]

    return None


class GenericCsvImporter:
    """
    Fallback for any other bank: needs a date, a description and either
    an Amount column (negative = money out) or Debit/Credit columns.
    The account is named after the file, e.g. "chase_checking.csv".
    """

    institution = "other"
    import_type = "cash"
    display_name = "Other bank (generic CSV)"

    @classmethod
    def matches(cls, headers) -> bool:
        has_amount = _find(headers, AMOUNT_COLUMNS) or (
            _find(headers, DEBIT_COLUMNS) and _find(headers, CREDIT_COLUMNS)
        )
        return bool(_find(headers, DATE_COLUMNS) and _find(headers, DESCRIPTION_COLUMNS) and has_amount)

    def parse(self, file_path: Path) -> ParsedFile:
        headers, rows = read_csv(file_path)
        result = ParsedFile(self.institution, self.import_type, rows_read=len(rows))
        ids = SourceIds()

        date_col = _find(headers, DATE_COLUMNS)
        desc_col = _find(headers, DESCRIPTION_COLUMNS)
        amount_col = _find(headers, AMOUNT_COLUMNS)
        debit_col = _find(headers, DEBIT_COLUMNS)
        credit_col = _find(headers, CREDIT_COLUMNS)
        category_col = _find(headers, CATEGORY_COLUMNS)

        stem = file_path.stem.replace("_", " ").replace("-", " ").strip()
        is_card = "card" in stem.lower() or "credit" in stem.lower()
        account_name = stem.title() or "Imported account"

        for number, row in enumerate(rows, start=2):
            if not row.get(date_col):
                result.rows_skipped += 1
                continue

            when = parse_date(row[date_col])

            if amount_col:
                amount = parse_amount(row.get(amount_col))
            else:
                # Some banks write debits as negative numbers already.
                amount = parse_amount(row.get(credit_col)) - abs(parse_amount(row.get(debit_col)))

            description = row.get(desc_col, "")

            result.transactions.append(
                NormalizedTransaction(
                    transaction_date=when,
                    amount=amount,
                    transaction_type="credit" if amount > 0 else "debit",
                    description=description,
                    account_name=account_name,
                    institution=self.institution,
                    account_mask=account_name.lower(),
                    account_type="Credit Card" if is_card else "Checking",
                    original_category=row.get(category_col, "") if category_col else "",
                    source_file=file_path.name,
                    source_row=number,
                    source_id=ids.make(account_name, when, amount, description),
                )
            )

        return result
