from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QGridLayout

from database import finance
from ui import theme
from ui.paper_page import PaperPage
from ui.widgets import ProgressScribble, SketchButton, SketchCard, Stat, empty_state, label, note, row


class BudgetPage(PaperPage):
    """A monthly spending plan per category, checked against what really happened."""

    def __init__(self):
        super().__init__("Budget", "a plan for each month, and how it's going")
        self.month = None
        self.boxes = {}

    def build(self):
        months = finance.list_months()
        current = theme_today()

        if current not in months:
            months.insert(0, current)

        if self.month not in months:
            self.month = months[0] if finance.get_transaction_count() == 0 else finance.latest_month()

        picker = QComboBox()

        for m in months:
            picker.addItem(theme.month_label(m), m)

        picker.setCurrentIndex(months.index(self.month))
        picker.currentIndexChanged.connect(lambda i: self._set_month(picker.itemData(i)))
        self.content.addLayout(row(label("Month:", "handText"), picker, None))

        status = finance.get_budget_status(self.month)
        planned = sum(r["budget"] for r in status)
        spent = sum(r["spent"] for r in status)
        flow = {r["month"]: r for r in finance.get_monthly_cash_flow()}.get(self.month)
        income = flow["income"] if flow else 0

        # ---- summary --------------------------------------------------------
        summary = SketchCard(seed="budget-summary", style="outline")
        summary.add_layout(row(
            Stat("Planned", theme.money(planned)),
            Stat("Spent", theme.money(spent), tone="warn" if planned and spent > planned else "ink"),
            Stat("Left to spend", theme.money(planned - spent, signed=True), tone="good" if spent <= planned else "warn"),
            Stat("Income", theme.money(income), tone="blue"),
            None,
            spacing=44,
        ))

        if income and planned:
            summary.add(note(
                f"If you stick to this plan you keep {theme.money(income - planned)} "
                f"({(income - planned) / income:.0%} of income) to save or invest."
            ))

        self.content.addWidget(summary)

        # ---- per category ------------------------------------------------------
        card = SketchCard(
            "Category plan",
            "'usual' is your average over the three months before this one. "
            "A good first budget: start at your usual and trim the categories you care least about.",
            seed="budget-table",
        )

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(6)

        for column, heading in enumerate(("Category", "Budget", "Spent", "Usual", "")):
            grid.addWidget(label(heading, "sectionTitle"), 0, column)

        self.boxes = {}

        for index, item in enumerate(status, start=1):
            grid.addWidget(label(item["category"], "handText"), index, 0)

            if item["category_id"] is not None:
                box = QDoubleSpinBox()
                box.setRange(0, 1_000_000)
                box.setDecimals(0)
                box.setPrefix("$ ")
                box.setGroupSeparatorShown(True)
                box.setValue(item["budget"])
                box.setMaximumWidth(130)
                self.boxes[item["category_id"]] = (box, item)
                grid.addWidget(box, index, 1)
            else:
                grid.addWidget(label("sort these first", "pencilNote"), index, 1)

            spent_label = label(theme.money(item["spent"]), "handText")

            if item["budget"] and item["spent"] > item["budget"]:
                spent_label.setProperty("tone", "warn")
                spent_label.setObjectName("insight")

            grid.addWidget(spent_label, index, 2)
            grid.addWidget(label(theme.money(item["average"]), "pencilNote"), index, 3)

            fraction = item["spent"] / item["budget"] if item["budget"] else (1.01 if item["spent"] else 0)
            grid.addWidget(ProgressScribble(fraction, seed=f"b-{item['category']}"), index, 4)

        grid.setColumnStretch(4, 1)
        card.add_layout(grid)

        save = SketchButton("Save budget", primary=True)
        save.clicked.connect(self._save)
        suggest = SketchButton("Fill in: usual minus 10%")
        suggest.clicked.connect(self._suggest)
        card.add_layout(row(save, suggest, None))
        card.add(note("Budgets are the same every month; change them whenever life changes."))

        if not status:
            card.add(empty_state("No categories yet."))

        self.content.addWidget(card)

    def _set_month(self, month):
        self.month = month
        self.refresh()

    def _save(self):
        for category_id, (box, _) in self.boxes.items():
            finance.set_budget(category_id, box.value())

        self.refresh()

    def _suggest(self):
        """Pre-fill each box with 90% of the usual spend, rounded to $5. Nothing is saved until Save."""

        for box, item in self.boxes.values():
            if item["average"] > 0:
                box.setValue(round(item["average"] * 0.9 / 5) * 5)


def theme_today():
    from datetime import date

    return date.today().strftime("%Y-%m")
