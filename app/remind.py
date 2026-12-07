"""
Run by the weekly scheduled task (see reminders.py).

Shows a Windows notification if a statement is due, and exits quietly
otherwise. Clicking the notification opens LifeOS.

    python app/remind.py          check and notify only if something is due
    python app/remind.py --test   always show a sample notification
"""

import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

import reminders
from database.database import initialize_database
from imports.schedule import initialize_default_schedules


SHOW_FOR_SECONDS = 20


def notebook_icon() -> QIcon:
    """A small kraft notebook with a ruled page."""

    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor("#2E2A26"), 3))
    painter.setBrush(QColor("#C2A574"))
    painter.drawRoundedRect(QRectF(8, 4, 48, 56), 4, 4)
    painter.setBrush(QColor("#F6EDD6"))
    painter.drawRect(QRectF(18, 12, 32, 40))
    painter.setPen(QPen(QColor("#2F4B7C"), 2))

    for y in (22, 30, 38, 46):
        painter.drawLine(22, y, 46, y)

    painter.end()
    return QIcon(pixmap)


def open_lifeos():
    subprocess.Popen(
        [str(reminders.pythonw()), str(Path(__file__).with_name("main.py")), "--download"],
        cwd=str(Path(__file__).parent),
        creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
    )


def main():
    initialize_database()
    initialize_default_schedules()

    if "--test" in sys.argv:
        text = "This is what your weekly reminder looks like. Click it to open LifeOS and the bank browser."
    else:
        text = reminders.reminder_text(reminders.due_items())

    if not text:
        return

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    tray = QSystemTrayIcon(notebook_icon())
    tray.setToolTip("LifeOS")
    tray.show()

    def clicked():
        open_lifeos()
        app.quit()

    tray.messageClicked.connect(clicked)
    tray.activated.connect(lambda _reason: clicked())
    tray.showMessage("LifeOS: time to download statements", text, notebook_icon(), SHOW_FOR_SECONDS * 1000)

    QTimer.singleShot((SHOW_FOR_SECONDS + 5) * 1000, app.quit)
    app.exec()
    tray.hide()


if __name__ == "__main__":
    main()
