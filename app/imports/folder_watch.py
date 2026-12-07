"""
Automatic import from a watched folder (your Downloads folder by default).

Only files in a known bank / card format are touched. Any other CSV in
the folder (a spreadsheet, a work export...) is left exactly where it is.
Statements that are imported, or that were imported before, are moved
into LifeOS's own imports/processed folder so copies of your statements
don't pile up in Downloads. That can be switched off in Settings.
"""

from pathlib import Path

from database.database import get_setting, set_setting
from imports.engine import ImportEngine
from imports.importers.base import read_headers
from imports.registry import default_registry


# The generic importer would match almost any CSV, so it is not used for
# automatic imports; only formats that are unmistakably bank statements.
AUTO_INSTITUTIONS = ("capital_one", "advia")


def default_folder() -> Path:
    return Path.home() / "Downloads"


def watch_enabled() -> bool:
    return get_setting("watch_enabled", "1") == "1"


def watch_folder() -> Path:
    return Path(get_setting("watch_folder", "") or default_folder())


def move_after_import() -> bool:
    return get_setting("watch_move_files", "1") == "1"


def save_watch_settings(enabled: bool, folder: str, move_files: bool):
    set_setting("watch_enabled", "1" if enabled else "0")
    set_setting("watch_folder", folder)
    set_setting("watch_move_files", "1" if move_files else "0")


def is_statement(file_path: Path) -> bool:
    """True if the file is a CSV in one of the automatically importable formats."""

    if file_path.suffix.lower() != ".csv" or not file_path.is_file():
        return False

    try:
        importer = default_registry().detect(read_headers(file_path))
    except Exception:
        # Unreadable, still downloading, not really a CSV: not ours.
        return False

    return importer is not None and importer.institution in AUTO_INSTITUTIONS


def find_statements(folder: Path):
    folder = Path(folder)

    if not folder.is_dir():
        return []

    return sorted(path for path in folder.iterdir() if is_statement(path))


def import_folder(folder: Path = None, move_files: bool = None, engine: ImportEngine = None):
    """
    Import every statement found in the folder. Returns the ImportResults
    (empty when there was nothing to do).
    """

    folder = Path(folder) if folder else watch_folder()
    move_files = move_after_import() if move_files is None else move_files
    engine = engine or ImportEngine()
    results = []

    for path in find_statements(folder):
        result = engine.process_file(path)
        results.append(result)

        if move_files and result.status in ("imported", "duplicate"):
            try:
                engine.move_to_processed(path)
            except OSError:
                # Open in Excel or locked: it'll be tidied up next time.
                pass

    return results


def summarize(results, source: str) -> str:
    """One line for a notification, or "" when nothing new came in."""

    new = sum(r.records_imported for r in results if r.status == "imported")
    failed = [r for r in results if r.status == "failed"]

    parts = []

    if new:
        parts.append(f"{new} new transaction{'s' if new != 1 else ''} from {source}")

    if failed:
        parts.append(f"{len(failed)} file{'s' if len(failed) != 1 else ''} could not be read (see Imports)")

    return ". ".join(parts)
