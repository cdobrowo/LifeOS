from pathlib import Path

from imports.importers.base import SourceIds, mask, normalized_headers, parse_amount, parse_date, read_csv
from imports.models import BalanceSnapshot, NormalizedTransaction, ParsedFile


class AdviaImporter:
    """
    Advia Credit Union checking / savings export.

    Columns: Account Number, Post Date, Check, Description, Debit,
             Credit, Status, Balance, Classification

    Pending rows are skipped; they arrive again once they post.
    The running Balance column gives an end-of-day balance history.
    """

    institution = "advia"
    import_type = "cash"
    display_name = "Advia checking / savings"

    REQUIRED = {"account number", "post date", "description", "debit", "credit", "status", "balance"}

    @classmethod
    def matches(cls, headers) -> bool:
        return cls.REQUIRED <= normalized_headers(headers)

    def parse(self, file_path: Path) -> ParsedFile:
        _, rows = read_csv(file_path)
        result = ParsedFile(self.institution, self.import_type, rows_read=len(rows))
        ids = SourceIds()

        dated_rows = []

        for number, row in enumerate(rows, start=2):
            if not row.get("Post Date") or row.get("Status", "").upper() == "PENDING":
                result.rows_skipped += 1
                continue

            dated_rows.append((number, parse_date(row["Post Date"]), row))

        # Exports are usually newest-first. Work out the order so the
        # right row's running balance is used as each day's closing balance.
        newest_first = len(dated_rows) > 1 and dated_rows[0][1] > dated_rows[-1][1]
        closing = {}

        for number, when, row in dated_rows:
            account = mask(row.get("Account Number", ""))
            amount = parse_amount(row.get("Credit")) - parse_amount(row.get("Debit"))
            description = row.get("Description", "")
            # Advia numbers end in a share suffix such as "S0002". The file
            # doesn't say whether it's checking or savings, so the account is
            # named by its suffix; set the type on the Overview page.
            number_text = row.get("Account Number", "").strip()
            suffix = number_text[-5:] if len(number_text) >= 5 and number_text[-5].isalpha() else account
            name = f"Advia {suffix}".strip()

            result.transactions.append(
                NormalizedTransaction(
                    transaction_date=when,
                    amount=amount,
                    transaction_type="credit" if amount > 0 else "debit",
                    description=description,
                    account_name=name,
                    institution=self.institution,
                    account_mask=account,
                    account_type="Checking",
                    original_category=row.get("Classification", ""),
                    source_file=file_path.name,
                    source_row=number,
                    source_id=ids.make(account, when, amount, description),
                )
            )

            if row.get("Balance"):
                key = (account, when)

                if not newest_first or key not in closing:
                    closing[key] = (name, parse_amount(row["Balance"]))

        for (account, when), (name, balance) in closing.items():
            result.balances.append(
                BalanceSnapshot(name, self.institution, account, "Checking", when, balance)
            )

        return result
