from pathlib import Path

from imports.importers.base import read_headers
from imports.registry import default_registry


def detect_importer(file_path: Path):
    """
    Work out which importer understands this file by looking at its
    column headers rather than its name, so a renamed download still works.
    """

    file_path = Path(file_path)

    if file_path.suffix.lower() != ".csv":
        raise ValueError(f"{file_path.name} is not a CSV file. Download the statement as CSV.")

    headers = read_headers(file_path)
    importer = default_registry().detect(headers)

    if importer is None:
        raise ValueError(
            f"Did not recognise the columns in {file_path.name}: "
            f"{', '.join(headers) or 'no header row'}"
        )

    return importer


def detect_institution(file_path: Path) -> str:
    return detect_importer(file_path).institution
