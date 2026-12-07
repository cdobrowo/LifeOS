import pytest
from conftest import ADVIA_CSV, CAPITAL_ONE_CSV

from imports import folder_watch
from imports.engine import ImportEngine


# ============================================================
# Watched folder
# ============================================================

def test_folder_import_takes_statements_and_leaves_other_files(db, tmp_path):
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    (downloads / "Transactions (1).csv").write_text(CAPITAL_ONE_CSV.strip(), encoding="utf-8")
    (downloads / "export.csv").write_text(ADVIA_CSV.strip(), encoding="utf-8")
    (downloads / "grades.csv").write_text("date,description,amount\n2026-01-01,quiz,10\n", encoding="utf-8")
    (downloads / "photo.jpg").write_bytes(b"not a statement")

    engine = ImportEngine(tmp_path)
    results = folder_watch.import_folder(downloads, move_files=True, engine=engine)

    assert sorted(r.file_name for r in results) == ["Transactions (1).csv", "export.csv"]
    assert sorted(p.name for p in downloads.iterdir()) == ["grades.csv", "photo.jpg"]
    assert sorted(p.name for p in engine.processed_dir.iterdir()) == ["Transactions (1).csv", "export.csv"]
    assert "13 new transactions from Downloads" in folder_watch.summarize(results, "Downloads")


def test_folder_import_can_leave_files_in_place(db, tmp_path):
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    (downloads / "card.csv").write_text(CAPITAL_ONE_CSV.strip(), encoding="utf-8")

    engine = ImportEngine(tmp_path)
    folder_watch.import_folder(downloads, move_files=False, engine=engine)
    again = folder_watch.import_folder(downloads, move_files=False, engine=engine)

    assert (downloads / "card.csv").exists()
    assert again[0].status == "duplicate"
    assert folder_watch.summarize(again, "Downloads") == ""


def test_missing_folder_is_harmless(db, tmp_path):
    assert folder_watch.import_folder(tmp_path / "nope", engine=ImportEngine(tmp_path)) == []


# ============================================================
# Weekly reminder
# ============================================================

def test_reminder_lists_due_statements(db, write_csv):
    import reminders

    # Nothing imported yet: both supported statements are due.
    text = reminders.reminder_text(reminders.due_items())
    assert "Advia and Capital One statements are due" in text

    ImportEngine(db).process_file(write_csv("card.csv", CAPITAL_ONE_CSV))
    text = reminders.reminder_text(reminders.due_items())
    assert text.startswith("Your Advia statement is due")

    ImportEngine(db).process_file(write_csv("bank.csv", ADVIA_CSV))
    assert reminders.reminder_text(reminders.due_items()) == ""


def test_reminder_task_command_is_built_safely(monkeypatch):
    import reminders

    commands = []
    monkeypatch.setattr(reminders, "_powershell", lambda command: commands.append(command) or type("R", (), {"returncode": 0, "stderr": ""})())
    monkeypatch.setattr(reminders, "set_setting", lambda key, value: None)

    reminders.install("Sunday", "18:00")

    assert "-DaysOfWeek Sunday" in commands[0]
    assert "-At '18:00'" in commands[0]
    assert "-StartWhenAvailable" in commands[0]
    assert reminders._quote("it's") == "'it''s'"

    with pytest.raises(ValueError):
        reminders.install("Someday", "18:00")


# ============================================================
# Assisted download
# ============================================================

def test_download_starts_a_week_before_newest_transaction(db, write_csv):
    from datetime import date, timedelta

    from imports import assisted

    assert assisted.since_date("capital_one") == date.today() - timedelta(days=365)

    ImportEngine(db).process_file(write_csv("card.csv", CAPITAL_ONE_CSV))
    assert assisted.since_date("capital_one") == date(2026, 7, 21)
    assert "Jul 21, 2026" in assisted.instructions_for(assisted.BANKS[0])


def test_downloaded_file_names_are_safe():
    from imports import assisted

    assert assisted.safe_filename("advia", "../../evil name?.csv", "20260101") == "advia-20260101-.._.._evil_name_.csv"
