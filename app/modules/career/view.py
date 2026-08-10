from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class CareerPage(PaperPage):
    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Career")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("Your career information will live here.")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()