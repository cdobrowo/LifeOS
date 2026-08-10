from PySide6.QtWidgets import (
    QLabel,
    QVBoxLayout,
)

from ui.paper_page import PaperPage


class DashboardPage(PaperPage):
    def __init__(self):
        super().__init__()

        layout = self.layout()

        greeting = QLabel("Good afternoon, Cass")
        greeting.setObjectName("pageGreeting")

        date = QLabel("August 9, 2026")
        date.setObjectName("pageDate")

        title = QLabel("Today's Focus")
        title.setObjectName("sectionTitle")

        task_1 = QLabel("□ Review finances")
        task_2 = QLabel("□ Work on LifeOS")
        task_3 = QLabel("□ Apply to jobs")

        layout.addWidget(greeting)
        layout.addWidget(date)
        layout.addSpacing(30)
        layout.addWidget(title)
        layout.addWidget(task_1)
        layout.addWidget(task_2)
        layout.addWidget(task_3)
        layout.addStretch()