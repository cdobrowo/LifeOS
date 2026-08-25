from PySide6.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QFrame,
)

from ui.paper_page import PaperPage
from imports.schedule import get_import_status


class ImportsPage(PaperPage):

    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Imports")
        title.setObjectName("pageGreeting")

        subtitle = QLabel(
            "Financial data import status"
        )
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        statuses = get_import_status()

        for item in statuses:

            card = QFrame()
            card.setObjectName("importCard")

            card_layout = QVBoxLayout()
            card.setLayout(card_layout)

            institution = QLabel(
                self._display_name(
                    item["institution"]
                )
            )

            institution.setObjectName(
                "sectionTitle"
            )

            status_text = self._status_text(
                item
            )

            status = QLabel(status_text)

            card_layout.addWidget(
                institution
            )

            card_layout.addWidget(
                status
            )

            layout.addWidget(card)

        layout.addStretch()

    @staticmethod
    def _display_name(institution):

        names = {
            "capital_one": "Capital One",
            "advia": "Advia",
            "webull": "Webull",
            "vanguard": "Vanguard",
            "transamerica": "Transamerica",
            "coinbase": "Coinbase",
        }

        return names.get(
            institution,
            institution,
        )

    @staticmethod
    def _status_text(item):

        status = item["status"]

        if status == "never_imported":
            return "⚠ Never imported"

        if status == "overdue":
            return "⚠ Overdue"

        if status == "due":
            return "⚠ Due"

        return "✓ Current"