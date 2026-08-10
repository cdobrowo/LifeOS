from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class GoalsPage(PaperPage):
    def __init__(self):

        super().__init__()

        layout = self.layout()

        title = QLabel("Financial Goals")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("What you are working toward")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()