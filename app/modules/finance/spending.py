from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
)

from database import finance
from ui import theme
from ui.charts import HBarChart
from ui.paper_page import PaperPage
from ui.widgets import SketchButton, SketchCard, empty_state, label, note, row


TRANSFER = "(transfer, not spending)"


class SpendingPage(PaperPage):
    """Where the money went, and the place to fix categories."""

    def __init__(self):
        super().__init__("Spending", "where the money actually went")
        self.period = None
        self.search_text = ""
        self.only_uncategorized = False

    # ------------------------------------------------------------------

    def _periods(self):
        months = finance.list_months()
        periods = [(theme.month_label(m), m) for m in months]

        if len(months) > 1:
            periods.insert(0, ("Last 3 months", "last3"))
            periods.append(("Everything", "all"))

        return periods

    def _range(self):
        if self.period == "all":
            return None, None, 0

        if self.period == "last3":
            newest = finance.latest_month()
            return finance.month_bounds(finance.shift_month(newest, -2))[0], finance.month_bounds(newest)[1], 3

        start, end = finance.month_bounds(self.period)
        return start, end, 1

    def build(self):
        periods = self._periods()

        if not periods:
            self.content.addWidget(empty_state("Nothing to show yet. Import a bank or card statement first."))
            return

        if self.period not in [value for _, value in periods]:
            self.period = periods[1][1] if periods[0][1] == "last3" else periods[0][1]

        picker = QComboBox()

        for text, value in periods:
            picker.addItem(text, value)

        picker.setCurrentIndex([value for _, value in periods].index(self.period))
        picker.currentIndexChanged.connect(lambda i: self._set_period(picker.itemData(i)))
        self.content.addLayout(row(label("Showing:", "handText"), picker, None))

        start, end, month_count = self._range()

        # ---- categories -----------------------------------------------------
        categories = finance.get_spending_by_category(start, end)
        budgets = {}

        if month_count == 1:
            budgets = {r["category"]: r["budget"] for r in finance.get_budget_status(self.period)}

        total = sum(c["spending"] for c in categories)
        card = SketchCard(
            f"By category: {theme.money(total)}",
            "red dashed line = your monthly budget" if month_count == 1 else
            "totals for the whole period",
            seed="spend-categories",
        )

        if categories:
            card.add(HBarChart(
                [
                    {
                        "label": c["category"],
                        "value": c["spending"],
                        "limit": budgets.get(c["category"]) or None,
                    }
                    for c in categories
                ],
                seed=f"spend-{self.period}",
            ))
        else:
            card.add(empty_state("No spending in this period."))

        self.content.addWidget(card)

        # ---- merchants + recurring -------------------------------------------
        merchants = finance.get_top_merchants(start, end, 10)
        recurring = finance.get_recurring_charges()

        side = row(spacing=24)
        top = SketchCard("Top places", "where most of it went", seed="spend-merchants", style="outline")

        for m in merchants:
            top.add(label(f"{m['merchant']}: {theme.money(m['spending'])}  ({m['visits']}×)", "handText"))

        if not merchants:
            top.add(empty_state("Nothing yet."))

        side.addWidget(top, 1)

        subs = SketchCard("Recurring charges", "same place, same price, month after month", style="sticky", seed="spend-recurring")

        if recurring:
            for r in recurring:
                subs.add(label(f"{r['merchant']}: {theme.money(r['amount'], cents=True)}/mo  →  {theme.money(r['yearly'])}/yr", "insight"))

            subs.add(note(f"Total: {theme.money(sum(r['yearly'] for r in recurring))} a year. Which of these would you sign up for again today?"))
        else:
            subs.add(label("No repeating charges spotted in the last six months.", "insight", wrap=True))

        side.addWidget(subs, 1)
        self.content.addLayout(side)

        # ---- transactions ---------------------------------------------------
        self.content.addWidget(self._transactions_card(start, end))

    def _set_period(self, value):
        self.period = value
        self.refresh()

    # ------------------------------------------------------------------
    # Transactions table + re-categorizing
    # ------------------------------------------------------------------

    def _transactions_card(self, start, end):
        card = SketchCard("Transactions", "select rows, pick a category, then Apply", seed="spend-table")

        search = QLineEdit(self.search_text)
        search.setPlaceholderText("search descriptions…")
        search.returnPressed.connect(lambda: self._search(search.text()))

        only_uncategorized = QCheckBox("only uncategorized")
        only_uncategorized.setChecked(self.only_uncategorized)
        only_uncategorized.toggled.connect(self._toggle_uncategorized)

        find = SketchButton("Find")
        find.clicked.connect(lambda: self._search(search.text()))
        card.add_layout(row(search, find, only_uncategorized, None))

        rows = finance.get_transactions(
            None if self.only_uncategorized else start,
            None if self.only_uncategorized else end,
            search=self.search_text,
            uncategorized=self.only_uncategorized,
            limit=1500,
        )

        table = QTableWidget(len(rows), 5)
        table.setHorizontalHeaderLabels(["Date", "Description", "Category", "Account", "Amount"])
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setShowGrid(False)
        table.setWordWrap(False)
        header = table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.Stretch)

        for column in (0, 2, 3, 4):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)

        for index, txn in enumerate(rows):
            category = TRANSFER if txn["is_transfer"] else (txn["category"] or "?")
            cells = [txn["transaction_date"], txn["description"], category, txn["account"], theme.money(txn["amount"], cents=True)]

            for column, value in enumerate(cells):
                item = QTableWidgetItem(value)

                if column == 0:
                    item.setData(Qt.UserRole, txn["id"])

                if column == 1:
                    item.setToolTip(txn["description"])
                    item.setData(Qt.UserRole, txn["merchant"] or txn["description"])

                if column == 2 and category == "?":
                    item.setForeground(theme.RED_INK)

                if column == 4:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    item.setForeground(theme.GREEN_INK if txn["amount"] > 0 else theme.INK)

                table.setItem(index, column, item)

        table.setMinimumHeight(min(560, 60 + 30 * max(4, len(rows))))
        card.add(table)

        if len(rows) >= 1500:
            card.add(note("Showing the newest 1,500. Search or pick a month to narrow it down."))

        if not rows:
            card.add(empty_state("Nothing matches." if self.search_text or self.only_uncategorized else "No transactions in this period."))

        # Re-categorize controls.
        choice = QComboBox()

        for c in finance.get_categories():
            choice.addItem(c["name"], c["id"])

        choice.addItem(TRANSFER, "transfer")

        remember = QCheckBox("always use this for the merchant")
        remember.setChecked(True)
        apply = SketchButton("Apply", primary=True)
        apply.clicked.connect(lambda: self._apply(table, choice, remember))

        card.add_layout(row(label("Set selected to:", "handText"), choice, remember, apply, None))
        return card

    def _search(self, text):
        self.search_text = text.strip()
        self.refresh()

    def _toggle_uncategorized(self, checked):
        self.only_uncategorized = checked
        self.refresh()

    def _apply(self, table, choice, remember):
        rows = sorted({index.row() for index in table.selectedIndexes()})

        if not rows:
            QMessageBox.information(self, "LifeOS", "Select one or more transactions first.")
            return

        ids = [table.item(r, 0).data(Qt.UserRole) for r in rows]
        merchants = {table.item(r, 1).data(Qt.UserRole) for r in rows}
        value = choice.currentData()
        transfer = value == "transfer"

        finance.set_transaction_category(ids, None if transfer else value, is_transfer=transfer)
        changed = 0

        if remember.isChecked() and not transfer:
            for merchant in merchants:
                changed += finance.add_rule(merchant, value)

        self.data_changed()
        self.refresh()

        if changed:
            QMessageBox.information(
                self, "LifeOS",
                f"Done. The rule also sorted {changed} other transaction{'s' if changed != 1 else ''} from the same place.",
            )
