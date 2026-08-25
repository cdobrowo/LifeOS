from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QFrame,
    QHBoxLayout,
)

from imports.schedule import get_import_attention_count


class Sidebar(QWidget):

    def __init__(self):
        super().__init__()

        self.setFixedWidth(220)

        layout = QVBoxLayout()
        layout.setContentsMargins(
            20,
            30,
            20,
            30,
        )
        layout.setSpacing(8)

        self.setLayout(layout)

        title = QLabel("LifeOS")
        title.setObjectName("sidebarTitle")

        subtitle = QLabel(
            "Personal Operating System"
        )
        subtitle.setObjectName(
            "sidebarSubtitle"
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)

        separator = QFrame()
        separator.setFrameShape(
            QFrame.HLine
        )

        layout.addWidget(separator)
        layout.addSpacing(20)

        self.dashboard_button = QPushButton(
            "Dashboard"
        )

        self.finance_button = QPushButton(
            "Finance"
        )

        self.imports_button = QPushButton(
            "Imports"
        )

        self.career_button = QPushButton(
            "Career"
        )

        self.tasks_button = QPushButton(
            "Tasks"
        )

        self.settings_button = QPushButton(
            "Settings"
        )

        self.buttons = [
            self.dashboard_button,
            self.finance_button,
            self.imports_button,
            self.career_button,
            self.tasks_button,
            self.settings_button,
        ]

        layout.addWidget(
            self.dashboard_button
        )

        layout.addWidget(
            self.finance_button
        )

        self.imports_container = (
            QWidget()
        )

        imports_layout = QHBoxLayout()
        imports_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        imports_layout.setSpacing(8)

        self.imports_container.setLayout(
            imports_layout
        )

        imports_layout.addWidget(
            self.imports_button
        )

        self.import_badge = QLabel()

        self.import_badge.setAlignment(
            Qt.AlignCenter
        )

        self.import_badge.setFixedSize(
            22,
            22,
        )

        self.import_badge.setStyleSheet(
            """
            QLabel {
                background-color: #f4b8b8;
                color: #7a2020;
                border-radius: 11px;
                font-size: 11px;
                font-weight: bold;
            }
            """
        )

        imports_layout.addWidget(
            self.import_badge
        )

        layout.addWidget(
            self.imports_container
        )

        layout.addWidget(
            self.career_button
        )

        layout.addWidget(
            self.tasks_button
        )

        layout.addStretch()

        layout.addWidget(
            self.settings_button
        )

        self.update_import_badge()

        self.set_active(
            self.dashboard_button
        )

    def update_import_badge(self):

        count = get_import_attention_count()

        if count > 0:

            self.import_badge.setText(
                str(count)
            )

            self.import_badge.show()

        else:

            self.import_badge.hide()

    def set_active(self, active_button):

        for button in self.buttons:

            button.setProperty(
                "active",
                button is active_button,
            )

            button.style().unpolish(
                button
            )

            button.style().polish(
                button
            )

            button.update()