import json
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from database.database import PROJECT_ROOT
from imports.engine import ImportEngine
from imports.folder_watch import summarize
from ui.auto_import import AutoImporter
from ui.paper import desk_pixmap
from ui.sidebar import Sidebar

from modules.dashboard.view import DashboardPage
from modules.finance.view import FinancePage
from modules.finance.spending import SpendingPage
from modules.finance.flashcards import FlashcardsPage
from modules.finance.budget import BudgetPage
from modules.finance.goals import PlannerPage
from modules.imports.view import ImportsPage
from modules.career.view import CareerPage
from modules.tasks.view import TasksPage
from modules.settings.view import SettingsPage


# (sidebar heading, [(key, label, page class)])
# A heading of "-" pushes the rest of the entries to the bottom.
NAVIGATION = [
    (None, [("dashboard", "Today", DashboardPage)]),
    ("money", [
        ("finance", "Overview", FinancePage),
        ("spending", "Spending", SpendingPage),
        ("flashcards", "Flashcards", FlashcardsPage),
        ("budget", "Budget", BudgetPage),
        ("planner", "Plan & Goals", PlannerPage),
        ("imports", "Imports", ImportsPage),
    ]),
    ("later", [
        ("career", "Career", CareerPage),
        ("tasks", "Tasks", TasksPage),
    ]),
    ("-", [("settings", "Settings", SettingsPage)]),
]


APP_DIR = Path(__file__).resolve().parents[1]


class Desk(QWidget):
    """The wooden-ish desk the notebook lies on."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, desk_pixmap(self.width(), self.height()))
        painter.end()


class LifeOSWindow(QMainWindow):

    def __init__(self, start_download: bool = False):
        super().__init__()

        self.download_process = None
        self.setWindowTitle("LifeOS")
        self.resize(1320, 880)
        self.setMinimumSize(980, 640)

        desk = Desk()
        self.setCentralWidget(desk)

        layout = QHBoxLayout(desk)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar(
            [(heading, [(key, text) for key, text, _ in entries]) for heading, entries in NAVIGATION]
        )

        self.pages = QStackedWidget()
        self.page_by_key = {}

        for _, entries in NAVIGATION:
            for key, _, page_class in entries:
                page = page_class()
                page.navigate = self.navigate
                page.data_changed = self.on_data_changed
                self.page_by_key[key] = page
                self.pages.addWidget(page)
                self.sidebar.buttons[key].clicked.connect(lambda _=False, k=key: self.navigate(k))

        layout.addWidget(self.sidebar)
        layout.addWidget(self.pages, 1)

        # Sticky-note notification in the bottom-right corner.
        self.toast = QLabel(desk)
        self.toast.setObjectName("toast")
        self.toast.setWordWrap(True)
        self.toast.setFixedWidth(340)
        self.toast.hide()
        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(self.toast.hide)

        self.auto_importer = AutoImporter(self)
        self.auto_importer.announce.connect(self.on_auto_import)

        self.navigate("dashboard")

        # Let the window appear first, then look for new statements.
        QTimer.singleShot(800, self.auto_importer.run_startup)

        if start_download:
            QTimer.singleShot(1500, self.start_download)

    # --------------------------------------------------------
    # Assisted download (runs app/fetch_statements.py)
    # --------------------------------------------------------

    def downloading(self) -> bool:
        return self.download_process is not None

    def start_download(self):
        if self.downloading():
            self.show_toast("The bank browser is already open.")
            return

        self.download_process = QProcess(self)
        self.download_process.setWorkingDirectory(str(APP_DIR))
        self.download_process.finished.connect(self._download_finished)
        # pythonw has no console window to flash up.
        python = Path(sys.executable).with_name("pythonw.exe")
        python = python if python.exists() else Path(sys.executable)
        self.download_process.start(str(python), [str(APP_DIR / "fetch_statements.py")])

        self.show_toast(
            "Opening the bank browser. Follow the yellow LifeOS bar at the bottom of each bank's page; "
            "close the browser when you're done.",
            seconds=14,
        )
        self._refresh_current()

    def _download_finished(self, exit_code, _status):
        self.download_process = None
        message = ""

        try:
            log = json.loads((PROJECT_ROOT / "imports" / "last-download.log").read_text(encoding="utf-8"))
        except Exception:
            log = {"ok": exit_code == 0}

        if not log.get("ok"):
            message = f"The bank browser stopped: {log.get('error', 'unknown problem')}"

        results = ImportEngine().process_inbox()
        imported = summarize(results, "the bank browser")

        if imported:
            message = imported + (f". {message}" if message else "")
        elif not message:
            message = "Bank browser closed: no new statements downloaded."

        self.on_auto_import(message)

    def _refresh_current(self):
        current = self.pages.currentWidget()

        if current is not None:
            current.refresh()

    def on_auto_import(self, message):
        self.show_toast(message)
        self.on_data_changed()
        self._refresh_current()

    def show_toast(self, message, seconds=9):
        self.toast.setText(message)
        self.toast.adjustSize()
        self._place_toast()
        self.toast.show()
        self.toast.raise_()
        self.toast_timer.start(seconds * 1000)

    def _place_toast(self):
        area = self.centralWidget().rect()
        self.toast.move(area.right() - self.toast.width() - 40, area.bottom() - self.toast.height() - 36)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self.toast.isVisible():
            self._place_toast()

    def navigate(self, key, **options):
        """Open a page. Options (e.g. period=..., category=...) go to the page's open_with()."""

        page = self.page_by_key[key]

        if options and hasattr(page, "open_with"):
            page.open_with(**options)

        page.refresh()
        self.pages.setCurrentWidget(page)
        self.sidebar.set_active(key)

    def on_data_changed(self):
        """Something was imported or edited: badges may need updating."""

        self.sidebar.update_import_badge()
