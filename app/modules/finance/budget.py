from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class BudgetPage(PaperPage):
    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Budget")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("Income and expenses")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()