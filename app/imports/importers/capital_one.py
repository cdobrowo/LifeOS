from pathlib import Path

from imports.importers.base import SourceIds, mask, normalized_headers, parse_amount, parse_date, read_csv
from imports.models import NormalizedTransaction, ParsedFile


class CapitalOneImporter:
    """
    Capital One credit card export (Account > Download Transactions > CSV).

    Columns: Transaction Date, Posted Date, Card No., Description,
             Category, Debit, Credit
    Debit = a purchase (money out), Credit = a payment or refund.
    """

    institution = "capital_one"
    import_type = "credit_card_transactions"
    display_name = "Capital One credit card"

    REQUIRED = {"transaction date", "posted date", "card no.", "description", "category", "debit", "credit"}

    @classmethod
    def matches(cls, headers) -> bool:
        return cls.REQUIRED <= normalized_headers(headers)

    def parse(self, file_path: Path) -> ParsedFile:
        _, rows = read_csv(file_path)
        result = ParsedFile(self.institution, self.import_type, rows_read=len(rows))
        ids = SourceIds()

        for number, row in enumerate(rows, start=2):
            if not row.get("Transaction Date"):
                result.rows_skipped += 1
                continue

            card = mask(row.get("Card No.", ""))
            when = parse_date(row["Transaction Date"])
            amount = parse_amount(row.get("Credit")) - parse_amount(row.get("Debit"))
            description = row.get("Description", "")

            result.transactions.append(
                NormalizedTransaction(
                    transaction_date=when,
                    amount=amount,
                    transaction_type="credit" if amount > 0 else "debit",
                    description=description,
                    account_name=f"Capital One card {card}".strip(),
                    institution=self.institution,
                    account_mask=card,
                    account_type="Credit Card",
                    original_category=row.get("Category", ""),
                    source_file=file_path.name,
                    source_row=number,
                    source_id=ids.make(card, when, amount, description),
                )
            )

        return result
