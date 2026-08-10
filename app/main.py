import sys

from PySide6.QtWidgets import QApplication

from database.database import initialize_database
from ui.main_window import LifeOSWindow


def main():
    initialize_database()

    app = QApplication(sys.argv)

    with open("app/ui/style.qss", "r") as file:
        app.setStyleSheet(file.read())

    window = LifeOSWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()