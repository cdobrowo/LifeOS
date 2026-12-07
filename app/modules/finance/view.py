from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QGridLayout,
    QLineEdit,
    QMessageBox,
)

from database import finance
from ui import theme
from ui.charts import ColumnChart, LineChart
from ui.paper_page import PaperPage
from ui.widgets import SketchButton, SketchCard, Stat, empty_state, label, note, row


def money_box(value: float = 0.0) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(-10_000_000, 10_000_000)
    box.setDecimals(2)
    box.setPrefix("$ ")
    box.setGroupSeparatorShown(True)
    box.setValue(value or 0)
    box.setMinimumWidth(120)
    return box


class FinancePage(PaperPage):
    """Net worth, monthly cash flow and every account in one place."""

    def __init__(self):
        super().__init__("Overview", "the whole financial picture on one page")

    def build(self):
        overview = finance.get_financial_overview()
        flow = finance.get_monthly_cash_flow(12)

        # ---- headline numbers -------------------------------------------
        head = SketchCard(seed="overview-head", style="outline")
        head.add_layout(row(
            Stat("Net worth", theme.money(overview["net_worth"]), "cash + investments - debt", tone="blue"),
            Stat("Cash", theme.money(overview["cash"])),
            Stat("Investments", theme.money(overview["investments"])),
            Stat("Debt", theme.money(overview["liabilities"]), tone="warn" if overview["liabilities"] else "ink"),
            None,
            spacing=44,
        ))
        self.content.addWidget(head)

        # ---- cash flow ------------------------------------------------------
        cash = SketchCard("Money in vs. money out", "the last 12 months; transfers between your accounts are left out. Click a month to open it.", seed="overview-flow")

        if flow:
            cash.add(ColumnChart(
                [theme.month_label(r["month"], short=True) for r in flow],
                [
                    ("came in", [r["income"] for r in flow], theme.GREEN_INK),
                    ("spent", [r["expenses"] for r in flow], theme.RED_INK),
                    ("invested", [r["invested"] for r in flow], theme.BLUE_INK),
                ],
                seed="overview-flow",
                on_click=lambda index, months=[r["month"] for r in flow]: self.navigate("spending", period=months[index]),
                click_hint="Click to see this month's spending",
            ))

            months = [r for r in flow if r["income"] > 0]

            if months:
                income = sum(r["income"] for r in months)
                kept = sum(r["net_cash_flow"] for r in months)
                cash.add(note(
                    f"Across these months you kept {kept / income:.0%} of what came in "
                    f"({theme.money(kept)} of {theme.money(income)})."
                ))
        else:
            cash.add(empty_state("Import a bank or card statement to see this chart."))

        self.content.addWidget(cash)

        # ---- net worth trend --------------------------------------------------
        history = finance.get_net_worth_history(24)

        if len(history) >= 2:
            worth = SketchCard("Net worth over time", "month-end balances", seed="overview-worth")
            worth.add(LineChart(
                [theme.month_label(h["date"], short=True) for h in history],
                [
                    ("net worth", [h["net_worth"] for h in history], theme.BLUE_INK, False),
                    ("debt", [h["liabilities"] for h in history], theme.RED_INK, True),
                ],
                seed="overview-worth",
            ))
            self.content.addWidget(worth)

        # ---- accounts ------------------------------------------------------------
        self.content.addWidget(self._accounts_card())

    # ------------------------------------------------------------------
    # Accounts
    # ------------------------------------------------------------------

    def _accounts_card(self):
        card = SketchCard(
            "Accounts",
            "Bank balances update on import. For cards, loans, 401(k)s and brokerages, "
            "write today's balance here (for debts, the amount you owe).",
            seed="overview-accounts",
        )

        accounts = finance.get_accounts()
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)

        for column, heading in enumerate(("Account", "Type", "Balance", "As of", "New balance", "")):
            grid.addWidget(label(heading, "sectionTitle"), 0, column)

        for index, account in enumerate(accounts, start=1):
            name = QLineEdit(account["name"])
            kind = QComboBox()
            kind.addItems(finance.ACCOUNT_TYPES)
            kind.setCurrentText(account["account_type"])

            balance = account["balance"]
            shown = label(theme.money(balance, cents=True) if balance is not None else "-", "handText")
            as_of = label(account["balance_date"] or "never", "pencilNote")
            new_balance = money_box(balance or 0)
            save = SketchButton("Save")

            save.clicked.connect(
                lambda _=False, a=account, n=name, k=kind, b=new_balance: self._save_account(a, n, k, b)
            )

            grid.addWidget(name, index, 0)
            grid.addWidget(kind, index, 1)
            grid.addWidget(shown, index, 2)
            grid.addWidget(as_of, index, 3)
            grid.addWidget(new_balance, index, 4)
            grid.addWidget(save, index, 5)

        grid.setColumnStretch(0, 3)
        card.add_layout(grid)

        if not accounts:
            card.add(empty_state("No accounts yet. They appear when you import a statement, or add one below."))

        # Add an account that has no CSV import (401k, brokerage, loan...).
        new_name = QLineEdit()
        new_name.setPlaceholderText("e.g. Vanguard 401(k)")
        new_type = QComboBox()
        new_type.addItems(finance.ACCOUNT_TYPES)
        new_type.setCurrentText("401(k)")
        new_balance = money_box()
        add = SketchButton("Add account", primary=True)
        add.clicked.connect(lambda: self._add_account(new_name, new_type, new_balance))

        card.add(label("Add an account by hand", "cardTitle"))
        card.add_layout(row(new_name, new_type, new_balance, add, None))
        return card

    def _save_account(self, account, name_box, type_box, balance_box):
        finance.update_account(account["id"], name_box.text().strip() or None, type_box.currentText())

        if account["balance"] is None or abs(balance_box.value() - account["balance"]) > 0.004:
            finance.record_balance(account["id"], balance_box.value())

        self.refresh()

    def _add_account(self, name_box, type_box, balance_box):
        name = name_box.text().strip()

        if not name:
            QMessageBox.information(self, "LifeOS", "Give the account a name first.")
            return

        account_id = finance.add_account(name, type_box.currentText())
        finance.record_balance(account_id, balance_box.value())
        self.refresh()
