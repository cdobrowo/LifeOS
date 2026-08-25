from PySide6.QtWidgets import QLabel, QGridLayout

from ui.paper_page import PaperPage
from database.finance import get_financial_overview


class FinanceOverviewPage(PaperPage):

    def __init__(self):
        super().__init__()

        layout = self.layout()

        title = QLabel("Financial Overview")
        title.setObjectName("pageGreeting")

        subtitle = QLabel("Where you stand today")
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        data = get_financial_overview()

        grid = QGridLayout()
        grid.setSpacing(30)

        net_worth = QLabel(
            f"NET WORTH\n\n"
            f"${data['net_worth']:,.2f}"
        )

        cash = QLabel(
            f"CASH\n\n"
            f"${data['cash']:,.2f}"
        )

        investments = QLabel(
            f"INVESTMENTS\n\n"
            f"${data['investments']:,.2f}"
        )

        liabilities = QLabel(
            f"DEBT\n\n"
            f"${data['liabilities']:,.2f}"
        )

        grid.addWidget(net_worth, 0, 0)
        grid.addWidget(cash, 0, 1)
        grid.addWidget(investments, 1, 0)
        grid.addWidget(liabilities, 1, 1)

        layout.addLayout(grid)
        layout.addStretch()