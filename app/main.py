from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication

from ui.main_window import LifeOSWindow
from database.database import initialize_database
from imports.schedule import initialize_default_schedules


def main():
    initialize_database()
    initialize_default_schedules()

    app = QApplication(sys.argv)

    # main.py lives inside the app directory.
    # Therefore ui/style.qss is relative to this file's directory.
    app_dir = Path(__file__).resolve().parent
    stylesheet_path = app_dir / "ui" / "style.qss"

    with open(stylesheet_path, "r", encoding="utf-8") as file:
        app.setStyleSheet(file.read())

    window = LifeOSWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()