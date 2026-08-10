from PySide6.QtWidgets import (
    QFrame,
    QVBoxLayout,
)


class PaperPage(QFrame):
    def __init__(self):
        super().__init__()

        self.setObjectName("paperPage")

        layout = QVBoxLayout()
        layout.setContentsMargins(55, 45, 55, 45)
        layout.setSpacing(20)

        self.setLayout(layout)