from pathlib import Path
import hashlib
import shutil

from database.database import get_connection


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


class ImportEngine:
    """
    Central engine responsible for:

        file discovery
        file hashing
        duplicate-file detection
        import tracking
        file movement
    """

    def __init__(self, project_root: Path):

        self.project_root = Path(project_root)

        self.incoming_dir = (
            self.project_root
            / "imports"
            / "incoming"
        )

        self.processed_dir = (
            self.project_root
            / "imports"
            / "processed"
        )

        self.errors_dir = (
            self.project_root
            / "imports"
            / "errors"
        )

        self.archive_dir = (
            self.project_root
            / "imports"
            / "archive"
        )

        self._create_directories()

    # --------------------------------------------------------
    # DIRECTORY SETUP
    # --------------------------------------------------------

    def _create_directories(self):

        self.incoming_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.processed_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.errors_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.archive_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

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
                LIMIT 1
                """,
                (file_hash,),
            ).fetchone()

            return row is not None

        finally:
            connection.close()

    # --------------------------------------------------------
    # RECORD IMPORT
    # --------------------------------------------------------

    def record_import(
        self,
        institution,
        file_name,
        file_hash,
        import_type,
        status,
        records_read=0,
        records_imported=0,
        records_skipped=0,
        records_failed=0,
        error_message=None,
    ):

        connection = get_connection()

        try:

            connection.execute(
                """
                INSERT INTO finance_import (
                    institution,
                    file_name,
                    file_hash,
                    import_type,
                    status,
                    records_read,
                    records_imported,
                    records_skipped,
                    records_failed,
                    error_message
                )

                VALUES (
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?
                )
                """,
                (
                    institution,
                    file_name,
                    file_hash,
                    import_type,
                    status,
                    records_read,
                    records_imported,
                    records_skipped,
                    records_failed,
                    error_message,
                ),
            )

            connection.commit()

        finally:
            connection.close()

    # --------------------------------------------------------
    # MOVE PROCESSED FILE
    # --------------------------------------------------------

    def move_to_processed(
        self,
        file_path: Path,
    ):

        destination = (
            self.processed_dir
            / file_path.name
        )

        shutil.move(
            str(file_path),
            str(destination),
        )

    # --------------------------------------------------------
    # MOVE FAILED FILE
    # --------------------------------------------------------

    def move_to_errors(
        self,
        file_path: Path,
    ):

        destination = (
            self.errors_dir
            / file_path.name
        )

        shutil.move(
            str(file_path),
            str(destination),
        )

    # --------------------------------------------------------
    # DISCOVER FILES
    # --------------------------------------------------------

    def discover_files(self):

        return sorted(
            file_path
            for file_path in self.incoming_dir.iterdir()
            if file_path.is_file()
        )

    # --------------------------------------------------------
    # PROCESS FILE
    # --------------------------------------------------------

    def process_file(
        self,
        file_path: Path,
        institution: str,
        import_type: str,
    ) -> ImportResult:

        file_path = Path(file_path)

        file_hash = self.calculate_file_hash(
            file_path
        )

        # ----------------------------------------------------
        # DUPLICATE FILE
        # ----------------------------------------------------

        if self.file_already_imported(
            file_hash
        ):

            return ImportResult(
                institution=institution,
                file_name=file_path.name,
                status="duplicate",
            )

        # ----------------------------------------------------
        # IMPORT NOT IMPLEMENTED YET
        # ----------------------------------------------------

        raise NotImplementedError(
            "Institution-specific importers "
            "have not been connected yet."
        )