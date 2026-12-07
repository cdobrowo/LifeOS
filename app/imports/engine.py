from datetime import date, timedelta
from pathlib import Path
import hashlib
import shutil

from database.database import PROJECT_ROOT, get_connection
from imports.categorize import categorize, is_transfer, load_rules, normalize_merchant
from imports.detectors import detect_importer


class ImportResult:

    def __init__(
        self,
        institution,
        file_name,
        status,
        records_read=0,
        records_imported=0,
        records_skipped=0,
        records_failed=0,
        error_message=None,
    ):
        self.institution = institution
        self.file_name = file_name
        self.status = status
        self.records_read = records_read
        self.records_imported = records_imported
        self.records_skipped = records_skipped
        self.records_failed = records_failed
        self.error_message = error_message

    def summary(self) -> str:
        if self.status == "duplicate":
            return f"{self.file_name}: already imported, skipped."

        if self.status == "failed":
            return f"{self.file_name}: could not import. {self.error_message}"

        text = f"{self.file_name}: {self.records_imported} new transactions"

        if self.records_skipped:
            text += f", {self.records_skipped} skipped (already had them, or pending)"

        return text + "."


class ImportEngine:
    """
    Central engine responsible for:

        file discovery (the imports/incoming inbox folder)
        file hashing and duplicate-file detection
        format detection and parsing
        writing accounts, transactions and balances
        import tracking and schedules
        file movement
    """

    def __init__(self, project_root: Path = PROJECT_ROOT):

        self.project_root = Path(project_root)

        self.incoming_dir = self.project_root / "imports" / "incoming"
        self.processed_dir = self.project_root / "imports" / "processed"
        self.errors_dir = self.project_root / "imports" / "errors"
        self.archive_dir = self.project_root / "imports" / "archive"

        self._create_directories()

    # --------------------------------------------------------
    # DIRECTORY SETUP
    # --------------------------------------------------------

    def _create_directories(self):
        for folder in (self.incoming_dir, self.processed_dir, self.errors_dir, self.archive_dir):
            folder.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # FILE HASH
    # --------------------------------------------------------

    @staticmethod
    def calculate_file_hash(
        file_path: Path,
    ) -> str:

        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:

            while True:

                chunk = file.read(1024 * 1024)

                if not chunk:
                    break

                sha256.update(chunk)

        return sha256.hexdigest()

    # --------------------------------------------------------
    # DUPLICATE FILE CHECK
    # --------------------------------------------------------

    def file_already_imported(
        self,
        file_hash: str,
    ) -> bool:

        connection = get_connection()

        try:
            row = connection.execute(
                """
                SELECT id
                FROM finance_import
                WHERE file_hash = ?
                  AND status = 'imported'
                LIMIT 1
                """,
                (file_hash,),
            ).fetchone()

            return row is not None

        finally:
            connection.close()

    # --------------------------------------------------------
    # MOVE FILES
    # --------------------------------------------------------

    @staticmethod
    def _move(file_path: Path, folder: Path):
        destination = folder / file_path.name

        if destination.exists():
            destination = folder / f"{file_path.stem}-{date.today():%Y%m%d%H%M%S}{file_path.suffix}"

        shutil.move(str(file_path), str(destination))

    def move_to_processed(self, file_path: Path):
        self._move(Path(file_path), self.processed_dir)

    def move_to_errors(self, file_path: Path):
        self._move(Path(file_path), self.errors_dir)

    # --------------------------------------------------------
    # DISCOVER FILES
    # --------------------------------------------------------

    def discover_files(self):
        return sorted(
            file_path
            for file_path in self.incoming_dir.iterdir()
            if file_path.is_file() and file_path.suffix.lower() == ".csv"
        )

    def process_inbox(self):
        """Import every CSV in imports/incoming and file it away afterwards."""

        results = []

        for file_path in self.discover_files():
            result = self.process_file(file_path)

            if result.status == "failed":
                self.move_to_errors(file_path)
            else:
                self.move_to_processed(file_path)

            results.append(result)

        return results

    # --------------------------------------------------------
    # PROCESS FILE
    # --------------------------------------------------------

    def process_file(
        self,
        file_path: Path,
        institution: str = None,
        import_type: str = None,
    ) -> ImportResult:
        """
        Import one statement CSV. The file itself is left where it is;
        process_inbox() moves inbox files once they are done.
        """

        file_path = Path(file_path)
        file_hash = self.calculate_file_hash(file_path)

        if self.file_already_imported(file_hash):
            return ImportResult(
                institution=institution or "",
                file_name=file_path.name,
                status="duplicate",
            )

        try:
            importer = detect_importer(file_path)
            parsed = importer().parse(file_path)

        except Exception as error:
            self._record(institution or "unknown", file_path.name, file_hash, import_type or "unknown", "failed", error_message=str(error))
            return ImportResult(institution or "unknown", file_path.name, "failed", error_message=str(error))

        connection = get_connection()

        try:
            import_id = self._record(
                parsed.institution,
                file_path.name,
                file_hash,
                parsed.import_type,
                "processing",
                connection=connection,
            )

            imported, skipped = self._store(connection, parsed, import_id)
            skipped += parsed.rows_skipped

            connection.execute(
                """
                UPDATE finance_import
                SET status = 'imported',
                    records_read = ?,
                    records_imported = ?,
                    records_skipped = ?
                WHERE id = ?
                """,
                (parsed.rows_read, imported, skipped, import_id),
            )

            self._update_schedule(connection, parsed.institution, parsed.import_type)
            connection.commit()

        except Exception as error:
            connection.rollback()
            self._record(parsed.institution, file_path.name, file_hash, parsed.import_type, "failed", error_message=str(error))
            return ImportResult(parsed.institution, file_path.name, "failed", error_message=str(error))

        finally:
            connection.close()

        return ImportResult(
            institution=parsed.institution,
            file_name=file_path.name,
            status="imported",
            records_read=parsed.rows_read,
            records_imported=imported,
            records_skipped=skipped,
        )

    # --------------------------------------------------------
    # DATABASE WRITES
    # --------------------------------------------------------

    def _record(self, institution, file_name, file_hash, import_type, status, error_message=None, connection=None):
        own_connection = connection is None
        connection = connection or get_connection()

        try:
            connection.execute(
                """
                INSERT INTO finance_import (
                    institution, file_name, file_hash, import_type, status, error_message
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(file_hash) DO UPDATE SET
                    institution = excluded.institution,
                    file_name = excluded.file_name,
                    import_type = excluded.import_type,
                    status = excluded.status,
                    error_message = excluded.error_message,
                    imported_at = CURRENT_TIMESTAMP
                """,
                (institution, file_name, file_hash, import_type, status, error_message),
            )

            row = connection.execute(
                "SELECT id FROM finance_import WHERE file_hash = ?", (file_hash,)
            ).fetchone()

            if own_connection:
                connection.commit()

            return row["id"]

        finally:
            if own_connection:
                connection.close()

    @staticmethod
    def _account_id(connection, cache, institution, name, mask, account_type, account_id=None):
        if account_id:
            return account_id

        key = (institution, mask or name)

        if key in cache:
            return cache[key]

        row = connection.execute(
            """
            SELECT id FROM account
            WHERE institution = ? AND COALESCE(account_mask, name) = ?
            """,
            key,
        ).fetchone()

        if row:
            account_id = row["id"]
        else:
            household_id = connection.execute("SELECT id FROM household ORDER BY id LIMIT 1").fetchone()["id"]
            account_id = connection.execute(
                """
                INSERT INTO account (household_id, name, account_type, institution, account_mask)
                VALUES (?, ?, ?, ?, ?)
                """,
                (household_id, name, account_type, institution, mask or name),
            ).lastrowid

        cache[key] = account_id
        return account_id

    def _store(self, connection, parsed, import_id):
        rules = load_rules(connection)
        category_ids = {
            row["name"]: row["id"]
            for row in connection.execute("SELECT id, name FROM transaction_category")
        }

        accounts = {}
        imported = skipped = 0

        for txn in parsed.transactions:
            account_id = self._account_id(
                connection, accounts, txn.institution, txn.account_name, txn.account_mask, txn.account_type,
                txn.account_id,
            )

            if self._matches_existing(connection, account_id, txn):
                skipped += 1
                continue

            transfer = is_transfer(txn.description, txn.original_category)
            category = None

            if not transfer:
                category = categorize(
                    txn.description,
                    txn.original_category,
                    txn.amount,
                    rules,
                    txn.account_type == "Credit Card",
                )

            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO financial_transaction (
                    account_id, transaction_date, amount, transaction_type,
                    category_id, description, merchant, original_category,
                    is_transfer, source_id, import_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    account_id,
                    txn.transaction_date.isoformat(),
                    round(txn.amount, 2),
                    txn.transaction_type,
                    category_ids.get(category),
                    txn.description,
                    normalize_merchant(txn.description),
                    txn.original_category,
                    int(transfer),
                    txn.source_id,
                    import_id,
                ),
            )

            if cursor.rowcount:
                imported += 1
            else:
                skipped += 1

        for snapshot in parsed.balances:
            account_id = self._account_id(
                connection, accounts, snapshot.institution, snapshot.account_name,
                snapshot.account_mask, snapshot.account_type, snapshot.account_id,
            )

            connection.execute(
                """
                INSERT INTO account_balance (account_id, balance_date, balance, source)
                VALUES (?, ?, ?, 'import')
                ON CONFLICT(account_id, balance_date) DO UPDATE SET
                    balance = excluded.balance,
                    source = excluded.source
                """,
                (account_id, snapshot.balance_date.isoformat(), snapshot.balance),
            )

        return imported, skipped

    @staticmethod
    def _matches_existing(connection, account_id, txn) -> bool:
        """
        True when the transaction is already in the account under another
        source. A bank sync and a CSV of the same account describe the same
        purchases with different ids (and sometimes dates a day or two apart),
        so a synced row and a CSV row with the same amount within four days
        are treated as one. Each row can stand in for only one other.
        """

        if not txn.source_id:
            return False

        if connection.execute(
            "SELECT 1 FROM financial_transaction WHERE account_id = ? AND matched_source_id = ?",
            (account_id, txn.source_id),
        ).fetchone():
            return True

        # Already stored under its own id: INSERT OR IGNORE will skip it.
        if connection.execute(
            "SELECT 1 FROM financial_transaction WHERE account_id = ? AND source_id = ?",
            (account_id, txn.source_id),
        ).fetchone():
            return False

        synced = txn.source_id.startswith("sf:")

        when = txn.transaction_date
        twin = connection.execute(
            """
            SELECT id FROM financial_transaction
            WHERE account_id = ?
              AND matched_source_id IS NULL
              AND (COALESCE(source_id, '') LIKE 'sf:%') = ?
              AND ROUND(amount, 2) = ROUND(?, 2)
              AND transaction_date BETWEEN ? AND ?
            ORDER BY ABS(julianday(transaction_date) - julianday(?))
            LIMIT 1
            """,
            (
                account_id,
                int(not synced),
                txn.amount,
                (when - timedelta(days=4)).isoformat(),
                (when + timedelta(days=4)).isoformat(),
                when.isoformat(),
            ),
        ).fetchone()

        if twin:
            connection.execute(
                "UPDATE financial_transaction SET matched_source_id = ? WHERE id = ?",
                (txn.source_id, twin["id"]),
            )
            return True

        return False

    def store_parsed(self, parsed, label: str) -> ImportResult:
        """Store transactions that did not come from a file (bank sync)."""

        connection = get_connection()

        try:
            import_id = self._record(
                parsed.institution,
                label,
                hashlib.sha256(label.encode("utf-8")).hexdigest(),
                parsed.import_type,
                "processing",
                connection=connection,
            )

            imported, skipped = self._store(connection, parsed, import_id)

            connection.execute(
                """
                UPDATE finance_import
                SET status = 'imported', records_read = ?, records_imported = ?, records_skipped = ?
                WHERE id = ?
                """,
                (parsed.rows_read, imported, skipped + parsed.rows_skipped, import_id),
            )

            # Synced accounts that are also imported by CSV count as up to date.
            institutions = {
                row["institution"]
                for row in connection.execute(
                    f"""
                    SELECT DISTINCT institution FROM account
                    WHERE id IN ({",".join("?" * len(parsed.transactions))})
                    """,
                    [t.account_id for t in parsed.transactions],
                )
            } if parsed.transactions else set()

            for institution in institutions:
                for row in connection.execute(
                    "SELECT import_type FROM finance_import_schedule WHERE institution = ?", (institution,)
                ).fetchall():
                    self._update_schedule(connection, institution, row["import_type"])

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

        return ImportResult(parsed.institution, label, "imported", parsed.rows_read, imported, skipped + parsed.rows_skipped)

    @staticmethod
    def _update_schedule(connection, institution, import_type):
        row = connection.execute(
            """
            SELECT id, expected_interval_days FROM finance_import_schedule
            WHERE institution = ? AND import_type = ?
            """,
            (institution, import_type),
        ).fetchone()

        if not row:
            return

        today = date.today()

        connection.execute(
            """
            UPDATE finance_import_schedule
            SET last_successful_import = ?,
                next_due_date = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (today.isoformat(), (today + timedelta(days=row["expected_interval_days"])).isoformat(), row["id"]),
        )
