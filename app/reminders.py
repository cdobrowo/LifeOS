"""
Weekly "time to download your statements" reminder.

A Windows scheduled task runs app/remind.py once a week. It checks the
import schedule and, only if a statement is due, shows a Windows
notification. Clicking it opens LifeOS, which then picks the downloaded
files up from the watched folder. Nothing runs in between.

The task is created and removed from Settings. If the computer is off at
the chosen time, Windows runs it as soon as it's back on.
"""

import subprocess
import sys
from pathlib import Path

from database.database import get_setting, set_setting


TASK_NAME = "LifeOS statement reminder"
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

APP_DIR = Path(__file__).resolve().parent
SCRIPT = APP_DIR / "remind.py"

NAMES = {
    "capital_one": "Capital One",
    "advia": "Advia",
}


def supported() -> bool:
    return sys.platform == "win32"


# ------------------------------------------------------------
# What's due
# ------------------------------------------------------------

def due_items():
    """Statements that are due, overdue or never imported, for institutions LifeOS can import."""

    from imports.registry import SUPPORTED_INSTITUTIONS
    from imports.schedule import get_import_status

    return [
        item for item in get_import_status()
        if item["institution"] in SUPPORTED_INSTITUTIONS
        and item["status"] in ("due", "overdue", "never_imported")
    ]


def reminder_text(items) -> str:
    if not items:
        return ""

    names = [NAMES.get(item["institution"], item["institution"]) for item in items]
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    plural = "statement is" if len(names) == 1 else "statements are"

    return (
        f"Your {joined} {plural} due. Click here: LifeOS opens your banks "
        f"in its browser and imports the CSVs you download."
    )


# ------------------------------------------------------------
# Settings
# ------------------------------------------------------------

def reminder_day() -> str:
    return get_setting("reminder_day", "Sunday")


def reminder_time() -> str:
    return get_setting("reminder_time", "18:00")


def reminder_enabled() -> bool:
    return get_setting("reminder_enabled", "0") == "1"


# ------------------------------------------------------------
# Windows scheduled task
# ------------------------------------------------------------

def pythonw() -> Path:
    """The windowless Python next to the one running LifeOS, so no console flashes up."""

    candidate = Path(sys.executable).with_name("pythonw.exe")
    return candidate if candidate.exists() else Path(sys.executable)


def _quote(text) -> str:
    """Single-quote a value for PowerShell."""

    return "'" + str(text).replace("'", "''") + "'"


def _powershell(command: str):
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True,
        text=True,
        timeout=60,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def install(day: str, time: str):
    """Create (or replace) the weekly task. Raises RuntimeError on failure."""

    if day not in DAYS:
        raise ValueError(f"Unknown day: {day}")

    hour, minute = (int(part) for part in time.split(":"))
    time = f"{hour:02d}:{minute:02d}"

    command = f"""
        $action = New-ScheduledTaskAction -Execute {_quote(pythonw())} `
            -Argument {_quote('"' + str(SCRIPT) + '"')} -WorkingDirectory {_quote(APP_DIR)}
        $trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek {day} -At {_quote(time)}
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
            -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 5)
        Register-ScheduledTask -TaskName {_quote(TASK_NAME)} -Action $action -Trigger $trigger `
            -Settings $settings -Description 'Reminds you to download bank and card statements for LifeOS.' `
            -Force | Out-Null
    """

    result = _powershell(command)

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Windows did not accept the scheduled task.")

    set_setting("reminder_enabled", "1")
    set_setting("reminder_day", day)
    set_setting("reminder_time", time)


def uninstall():
    _powershell(f"Unregister-ScheduledTask -TaskName {_quote(TASK_NAME)} -Confirm:$false -ErrorAction SilentlyContinue")
    set_setting("reminder_enabled", "0")


def is_installed() -> bool:
    if not supported():
        return False

    result = _powershell(f"if (Get-ScheduledTask -TaskName {_quote(TASK_NAME)} -ErrorAction SilentlyContinue) {{ 'yes' }}")
    return result.stdout.strip() == "yes"
