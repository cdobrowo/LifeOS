from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class ForecastingPage(PaperPage):
    def __init__(self):

        super().__init__()

        layout = self.layout()

        title = QLabel("Forecasting")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("Explore what happens if...")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()