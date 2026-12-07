from PySide6.QtCore import QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QWidget,
)

from ui.auto_import import AutoImporter
from ui.paper import desk_pixmap
from ui.sidebar import Sidebar

from modules.dashboard.view import DashboardPage
from modules.finance.view import FinancePage
from modules.finance.spending import SpendingPage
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


class Desk(QWidget):
    """The wooden-ish desk the notebook lies on."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, desk_pixmap(self.width(), self.height()))
        painter.end()


class LifeOSWindow(QMainWindow):

    def __init__(self):
        super().__init__()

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

    def on_auto_import(self, message):
        self.show_toast(message)
        self.on_data_changed()

        current = self.pages.currentWidget()

        if current is not None:
            current.refresh()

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

    def navigate(self, key):
        page = self.page_by_key[key]
        page.refresh()
        self.pages.setCurrentWidget(page)
        self.sidebar.set_active(key)

    def on_data_changed(self):
        """Something was imported or edited: badges may need updating."""

        self.sidebar.update_import_badge()
