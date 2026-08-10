from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class InvestmentsPage(PaperPage):
    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Investments")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("Portfolio and holdings")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()