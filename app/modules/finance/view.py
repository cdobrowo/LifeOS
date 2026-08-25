from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ui.paper_page import PaperPage
from database.finance import get_financial_overview


class MetricCard(QFrame):
    """
    Reusable financial metric card.
    """

    def __init__(
        self,
        title: str,
        value: str,
        subtitle: str = "",
    ):
        super().__init__()

        self.setObjectName("financeMetricCard")

        layout = QVBoxLayout()
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(6)

        self.setLayout(layout)

        title_label = QLabel(title.upper())
        title_label.setObjectName("financeMetricTitle")

        value_label = QLabel(value)
        value_label.setObjectName("financeMetricValue")

        value_label.setAlignment(
            Qt.AlignLeft | Qt.AlignVCenter
        )

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName(
                "financeMetricSubtitle"
            )

            layout.addWidget(subtitle_label)


class SectionCard(QFrame):
    """
    Reusable container for dashboard sections.
    """

    def __init__(
        self,
        title: str,
        subtitle: str = "",
    ):
        super().__init__()

        self.setObjectName("financeSectionCard")

        layout = QVBoxLayout()
        layout.setContentsMargins(22, 18, 22, 22)
        layout.setSpacing(8)

        self.setLayout(layout)

        title_label = QLabel(title)
        title_label.setObjectName(
            "financeSectionTitle"
        )

        layout.addWidget(title_label)

        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setObjectName(
                "financeSectionSubtitle"
            )

            layout.addWidget(subtitle_label)

        self.content_layout = layout

    def add_content(self, widget: QWidget):
        self.content_layout.addWidget(widget)


class FinancePage(PaperPage):

    def __init__(self):
        super().__init__()

        layout = self.layout()

        # --------------------------------------------------
        # HEADER
        # --------------------------------------------------

        title = QLabel("Finance")
        title.setObjectName("pageGreeting")

        subtitle = QLabel(
            "Your financial picture"
        )
        subtitle.setObjectName("pageDate")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addSpacing(25)

        # --------------------------------------------------
        # LOAD FINANCIAL DATA
        # --------------------------------------------------

        try:
            data = get_financial_overview()

        except Exception:
            data = {
                "net_worth": 0,
                "cash": 0,
                "investments": 0,
                "liabilities": 0,
            }

        # --------------------------------------------------
        # SUMMARY CARDS
        # --------------------------------------------------

        cards = QGridLayout()
        cards.setHorizontalSpacing(16)
        cards.setVerticalSpacing(16)

        net_worth = MetricCard(
            "Net Worth",
            self.money(data.get("net_worth")),
        )

        cash = MetricCard(
            "Cash",
            self.money(data.get("cash")),
        )

        investments = MetricCard(
            "Investments",
            self.money(data.get("investments")),
        )

        debt = MetricCard(
            "Debt",
            self.money(data.get("liabilities")),
        )

        cards.addWidget(
            net_worth,
            0,
            0,
        )

        cards.addWidget(
            cash,
            0,
            1,
        )

        cards.addWidget(
            investments,
            0,
            2,
        )

        cards.addWidget(
            debt,
            0,
            3,
        )

        layout.addLayout(cards)

        layout.addSpacing(20)

        # --------------------------------------------------
        # MAIN CONTENT
        # --------------------------------------------------

        content = QGridLayout()
        content.setHorizontalSpacing(16)
        content.setVerticalSpacing(16)

        # Net Worth section

        net_worth_section = SectionCard(
            "Net Worth",
            "Historical financial position",
        )

        net_worth_placeholder = QLabel(
            "Net worth history will appear here "
            "after historical account balances "
            "are imported."
        )

        net_worth_placeholder.setObjectName(
            "financePlaceholder"
        )

        net_worth_placeholder.setWordWrap(True)

        net_worth_section.add_content(
            net_worth_placeholder
        )

        # Cash Flow section

        cash_flow_section = SectionCard(
            "Cash Flow",
            "Income, spending, and savings",
        )

        cash_flow_placeholder = QLabel(
            "Cash flow analysis will appear here "
            "after transaction history is imported."
        )

        cash_flow_placeholder.setObjectName(
            "financePlaceholder"
        )

        cash_flow_placeholder.setWordWrap(True)

        cash_flow_section.add_content(
            cash_flow_placeholder
        )

        content.addWidget(
            net_worth_section,
            0,
            0,
        )

        content.addWidget(
            cash_flow_section,
            0,
            1,
        )

        # --------------------------------------------------
        # INVESTMENTS
        # --------------------------------------------------

        investments_section = SectionCard(
            "Investments",
            "Portfolio value and allocation",
        )

        investments_placeholder = QLabel(
            "Investment holdings will appear here "
            "after Webull, Vanguard, Transamerica, "
            "and Coinbase data is imported."
        )

        investments_placeholder.setObjectName(
            "financePlaceholder"
        )

        investments_placeholder.setWordWrap(True)

        investments_section.add_content(
            investments_placeholder
        )

        # --------------------------------------------------
        # SPENDING
        # --------------------------------------------------

        spending_section = SectionCard(
            "Spending",
            "Where your money is going",
        )

        spending_placeholder = QLabel(
            "Spending categories will appear here "
            "after bank and credit-card transactions "
            "are imported."
        )

        spending_placeholder.setObjectName(
            "financePlaceholder"
        )

        spending_placeholder.setWordWrap(True)

        spending_section.add_content(
            spending_placeholder
        )

        content.addWidget(
            investments_section,
            1,
            0,
        )

        content.addWidget(
            spending_section,
            1,
            1,
        )

        layout.addLayout(content)

        layout.addSpacing(20)

        # --------------------------------------------------
        # FORECASTING
        # --------------------------------------------------

        forecast_section = SectionCard(
            "Financial Forecast",
            "What happens if?",
        )

        forecast_placeholder = QLabel(
            "Forecasting will use your historical "
            "financial data, contribution assumptions, "
            "investment returns, inflation, and goals."
        )

        forecast_placeholder.setObjectName(
            "financePlaceholder"
        )

        forecast_placeholder.setWordWrap(True)

        forecast_section.add_content(
            forecast_placeholder
        )

        layout.addWidget(
            forecast_section
        )

        layout.addStretch()

    # ======================================================
    # HELPERS
    # ======================================================

    @staticmethod
    def money(value) -> str:
        """
        Format a financial value as currency.
        """

        if value is None:
            value = 0

        return f"${float(value):,.2f}"