from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class SettingsPage(PaperPage):
    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Settings")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("LifeOS settings will live here.")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()