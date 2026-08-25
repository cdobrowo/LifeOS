from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QStackedWidget,
)

from ui.sidebar import Sidebar

from modules.dashboard.view import DashboardPage
from modules.finance.view import FinancePage
from modules.imports.view import ImportsPage
from modules.career.view import CareerPage
from modules.tasks.view import TasksPage
from modules.settings.view import SettingsPage


class LifeOSWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("LifeOS")
        self.resize(1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        central_widget.setLayout(layout)

        self.sidebar = Sidebar()

        self.pages = QStackedWidget()

        self.dashboard_page = DashboardPage()
        self.finance_page = FinancePage()
        self.imports_page = ImportsPage()
        self.career_page = CareerPage()
        self.tasks_page = TasksPage()
        self.settings_page = SettingsPage()

        self.pages.addWidget(
            self.dashboard_page
        )

        self.pages.addWidget(
            self.finance_page
        )

        self.pages.addWidget(
            self.imports_page
        )

        self.pages.addWidget(
            self.career_page
        )

        self.pages.addWidget(
            self.tasks_page
        )

        self.pages.addWidget(
            self.settings_page
        )

        layout.addWidget(self.sidebar)
        layout.addWidget(self.pages)

        self.sidebar.dashboard_button.clicked.connect(
            self.show_dashboard
        )

        self.sidebar.finance_button.clicked.connect(
            self.show_finance
        )

        self.sidebar.imports_button.clicked.connect(
            self.show_imports
        )

        self.sidebar.career_button.clicked.connect(
            self.show_career
        )

        self.sidebar.tasks_button.clicked.connect(
            self.show_tasks
        )

        self.sidebar.settings_button.clicked.connect(
            self.show_settings
        )

    def show_dashboard(self):
        self.pages.setCurrentWidget(
            self.dashboard_page
        )

        self.sidebar.set_active(
            self.sidebar.dashboard_button
        )

    def show_finance(self):
        self.pages.setCurrentWidget(
            self.finance_page
        )

        self.sidebar.set_active(
            self.sidebar.finance_button
        )

    def show_imports(self):
        self.pages.setCurrentWidget(
            self.imports_page
        )

        self.sidebar.set_active(
            self.sidebar.imports_button
        )

    def show_career(self):
        self.pages.setCurrentWidget(
            self.career_page
        )

        self.sidebar.set_active(
            self.sidebar.career_button
        )

    def show_tasks(self):
        self.pages.setCurrentWidget(
            self.tasks_page
        )

        self.sidebar.set_active(
            self.sidebar.tasks_button
        )

    def show_settings(self):
        self.pages.setCurrentWidget(
            self.settings_page
        )

        self.sidebar.set_active(
            self.sidebar.settings_button
        )