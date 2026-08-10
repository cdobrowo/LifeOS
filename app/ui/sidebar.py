from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QFrame,
)


class Sidebar(QWidget):
    def __init__(self):
        super().__init__()

        self.setFixedWidth(220)

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 30, 20, 30)
        layout.setSpacing(8)
        self.setLayout(layout)

        title = QLabel("LifeOS")
        title.setObjectName("sidebarTitle")

        subtitle = QLabel("Personal Operating System")
        subtitle.setObjectName("sidebarSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)

        layout.addWidget(separator)
        layout.addSpacing(20)

        self.dashboard_button = QPushButton("Dashboard")
        self.finance_button = QPushButton("Finance")
        self.career_button = QPushButton("Career")
        self.tasks_button = QPushButton("Tasks")
        self.settings_button = QPushButton("Settings")

        self.buttons = [
            self.dashboard_button,
            self.finance_button,
            self.career_button,
            self.tasks_button,
            self.settings_button,
        ]

        layout.addWidget(self.dashboard_button)
        layout.addWidget(self.finance_button)
        layout.addWidget(self.career_button)
        layout.addWidget(self.tasks_button)

        layout.addStretch()

        layout.addWidget(self.settings_button)

        self.set_active(self.dashboard_button)

    def set_active(self, active_button):
        for button in self.buttons:
            button.setProperty("active", button is active_button)

            button.style().unpolish(button)
            button.style().polish(button)
            button.update()