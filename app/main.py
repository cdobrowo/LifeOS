from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication

from database.database import initialize_database
from imports.schedule import initialize_default_schedules
from ui import theme
from ui.main_window import LifeOSWindow


def load_stylesheet() -> str:
    # main.py lives inside the app directory, so ui/style.qss is relative to it.
    stylesheet_path = Path(__file__).resolve().parent / "ui" / "style.qss"
    text = stylesheet_path.read_text(encoding="utf-8")

    return text.replace("@HAND@", theme.hand_family()).replace("@BODY@", theme.body_family())


def main():
    initialize_database()
    initialize_default_schedules()

    app = QApplication(sys.argv)
    app.setApplicationName("LifeOS")
    app.setFont(theme.body_font(10))
    app.setStyleSheet(load_stylesheet())

    # --download: open the bank browser straight away (used by the weekly reminder).
    window = LifeOSWindow(start_download="--download" in sys.argv)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
