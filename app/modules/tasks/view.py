from PySide6.QtWidgets import QLabel

from ui.paper_page import PaperPage


class TasksPage(PaperPage):
    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Tasks")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("Your tasks will live here.")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()