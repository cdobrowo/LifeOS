from PySide6.QtWidgets import QLabel, QGridLayout

from ui.paper_page import PaperPage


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

        grid = QGridLayout()
        grid.setSpacing(30)

        net_worth = QLabel(
            "NET WORTH\n\n$124,380\n\n+2.4% this month"
        )

        cash = QLabel(
            "CASH\n\n"
            "Checking     $3,200\n"
            "Savings      $8,500"
        )

        investments = QLabel(
            "INVESTMENTS\n\n"
            "Retirement   $65,000\n"
            "Brokerage    $23,000\n\n"
            "Total        $88,000"
        )

        cash_flow = QLabel(
            "CASH FLOW\n\n"
            "Income       $4,500\n"
            "Expenses     $2,850\n\n"
            "Net          +$1,650"
        )

        grid.addWidget(net_worth, 0, 0)
        grid.addWidget(cash, 0, 1)
        grid.addWidget(investments, 1, 0)
        grid.addWidget(cash_flow, 1, 1)

        layout.addLayout(grid)
        layout.addStretch()