from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QDoubleSpinBox,
    QGridLayout,
    QLineEdit,
    QMessageBox,
    QSlider,
    QSpinBox,
)

from database import finance
from planning import calc
from ui import theme
from ui.charts import LineChart
from ui.paper_page import PaperPage
from ui.widgets import ProgressScribble, SketchButton, SketchCard, Stat, empty_state, label, note, row


# Categories most people can trim without changing how they live.
DISCRETIONARY = ("Restaurants", "Shopping", "Entertainment", "Subscriptions", "Travel", "Personal", "Cash & ATM")


def money_box(value=0.0, maximum=100_000_000):
    box = QDoubleSpinBox()
    box.setRange(0, maximum)
    box.setDecimals(0)
    box.setPrefix("$ ")
    box.setGroupSeparatorShown(True)
    box.setValue(value)
    box.setMinimumWidth(110)
    return box


class PlannerPage(PaperPage):
    """What-if planning: spend less, invest the difference, reach goals sooner."""

    def __init__(self):
        super().__init__("Plan & Goals", "spend a little less today, see what it becomes")
        self.chart = None

    def build(self):
        self.baseline = self._baseline()
        self._whatif_card()
        self._goals_card()

    # ------------------------------------------------------------------
    # Baseline: the last three full months
    # ------------------------------------------------------------------

    @staticmethod
    def _baseline():
        complete = set(finance.complete_months())
        flow = [r for r in finance.get_monthly_cash_flow() if r["month"] in complete][-3:]
        months = max(1, len(flow))

        newest = flow[-1]["month"] if flow else date.today().strftime("%Y-%m")
        averages = finance.get_category_averages(finance.shift_month(newest, 1), 3)

        return {
            "months": len(flow),
            "income": sum(r["income"] for r in flow) / months,
            "spending": sum(r["expenses"] for r in flow) / months,
            "invested": sum(r["invested"] for r in flow) / months,
            "categories": averages,
            "investments": finance.get_financial_overview()["investments"],
        }

    # ------------------------------------------------------------------
    # What if
    # ------------------------------------------------------------------

    def _whatif_card(self):
        base = self.baseline
        card = SketchCard(
            "What if I spent less?",
            f"Based on your average over the last {base['months'] or 'few'} complete months of statements.",
            seed="plan-whatif",
        )

        left = base["income"] - base["spending"]
        card.add_layout(row(
            Stat("Usual income", theme.money(base["income"]) + "/mo", tone="blue"),
            Stat("Usual spending", theme.money(base["spending"]) + "/mo"),
            Stat("Left over", theme.money(left, signed=True) + "/mo", tone="good" if left >= 0 else "warn"),
            Stat("Usually invested", theme.money(base["invested"]) + "/mo"),
            None,
            spacing=36,
        ))

        if not base["months"]:
            card.add(empty_state("Import a few months of statements to plan from real numbers."))

        # Controls.
        self.cut = QSlider(Qt.Horizontal)
        self.cut.setRange(0, 60)
        self.cut.setValue(20)
        self.cut.setMinimumWidth(220)
        self.cut_label = label("", "handText")

        self.category_checks = []
        checks = row(spacing=14)

        for name in DISCRETIONARY:
            average = base["categories"].get(name, 0)

            if average <= 0:
                continue

            check = QCheckBox(f"{name} ({theme.money(average)})".replace("&", "&&"))
            check.setChecked(True)
            check.setProperty("category", name)
            check.toggled.connect(self._recalculate)
            self.category_checks.append(check)
            checks.addWidget(check)

        checks.addStretch()

        self.extra = money_box(0, 100_000)
        self.rate = QDoubleSpinBox()
        self.rate.setRange(0, 15)
        self.rate.setDecimals(1)
        self.rate.setSuffix(" %")
        self.rate.setValue(7.0)
        self.years = QSpinBox()
        self.years.setRange(1, 50)
        self.years.setValue(20)
        self.years.setSuffix(" years")

        for widget in (self.extra, self.rate, self.years):
            widget.valueChanged.connect(self._recalculate)

        self.cut.valueChanged.connect(self._recalculate)

        card.add_layout(row(label("Cut by", "handText"), self.cut, self.cut_label, None))

        if self.category_checks:
            card.add(note("from these categories (usual monthly spend):"))
            card.add_layout(checks)
        else:
            card.add(note("No flexible spending found yet to trim."))

        card.add_layout(row(
            label("and invest an extra", "handText"), self.extra,
            label("a month, growing at", "handText"), self.rate,
            label("for", "handText"), self.years, None,
            spacing=10,
        ))

        self.result = label("", "insight", wrap=True)
        card.add(self.result)

        self.chart_holder = row()
        card.add_layout(self.chart_holder)
        card.add(note(
            "Growth is an assumption, not a promise. 7% is roughly the long-run stock market return "
            "after inflation, so the result is in today's dollars. Use 4-5% for a cautious plan."
        ))

        self.content.addWidget(card)
        self._recalculate()

    def _freed_per_month(self):
        chosen = [c.property("category") for c in self.category_checks if c.isChecked()]
        return calc.cut_savings(self.baseline["categories"], self.cut.value() / 100, chosen)

    def _recalculate(self, *_):
        base = self.baseline
        freed = self._freed_per_month()
        extra = self.extra.value()
        rate = self.rate.value() / 100
        years = self.years.value()

        self.cut_label.setText(f"{self.cut.value()}%  →  {theme.money(freed)}/mo freed up")

        start = base["investments"]
        usual = calc.future_value(base["invested"], rate, years, start)
        plan = calc.future_value(base["invested"] + freed + extra, rate, years, start)
        difference = plan[-1] - usual[-1]

        self.result.setProperty("tone", "good")
        self.result.setText(
            f"Investing {theme.money(freed + extra)} more each month ({theme.money((freed + extra) * 12)} a year) "
            f"turns into about {theme.money(difference)} extra after {years} years: "
            f"{theme.money(plan[-1])} instead of {theme.money(usual[-1])}."
        )
        self.result.style().unpolish(self.result)
        self.result.style().polish(self.result)

        if self.chart is not None:
            self.chart.setParent(None)
            self.chart.deleteLater()

        this_year = date.today().year
        self.chart = LineChart(
            [str(this_year + i) for i in range(years + 1)],
            [
                ("with the plan", plan, theme.GREEN_INK, False),
                ("as things are", usual, theme.PENCIL, True),
            ],
            seed="plan-chart",
        )
        self.chart_holder.addWidget(self.chart)

    # ------------------------------------------------------------------
    # Goals
    # ------------------------------------------------------------------

    def _goals_card(self):
        card = SketchCard("Goals", "an emergency fund, a trip, a down payment, paying off a card…", seed="plan-goals")
        goals = finance.get_financial_goals()
        monthly_left = max(0.0, self.baseline["income"] - self.baseline["spending"])

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(6)
        today = date.today()

        for index, goal in enumerate(goals):
            base_row = index * 3
            saved, target = goal["saved"], goal["target_amount"]

            title = f"{goal['name']}: {theme.money(saved)} of {theme.money(target)}"
            grid.addWidget(label(title, "cardTitle"), base_row, 0, 1, 3)
            grid.addWidget(ProgressScribble(saved / target if target else 0, theme.BLUE_INK, seed=f"goal-{goal['id']}"), base_row + 1, 0)

            if goal["target_date"]:
                due = date.fromisoformat(goal["target_date"])
                months = max(1, (due.year - today.year) * 12 + due.month - today.month)
                needed = calc.required_monthly(target, saved, months)
                advice = f"Put aside {theme.money(needed)} a month to hit it by {due:%B %Y}."
            else:
                months = calc.months_to_goal(target, saved, monthly_left)
                advice = (
                    f"At your usual leftover of {theme.money(monthly_left)}/mo: about {months} months."
                    if months else "Set a target date to get a monthly amount."
                )

            grid.addWidget(label(advice, "pencilNote", wrap=True), base_row + 2, 0)

            amount = money_box(0, 10_000_000)
            add = SketchButton("Add money")
            add.clicked.connect(lambda _=False, g=goal, a=amount: self._contribute(g, a))
            remove = SketchButton("Done / remove")
            remove.clicked.connect(lambda _=False, g=goal: self._remove(g))
            grid.addLayout(row(amount, add, remove), base_row + 1, 1)

        grid.setColumnStretch(0, 1)
        card.add_layout(grid)

        if not goals:
            card.add(empty_state("No goals yet. A good first one: an emergency fund of three months of spending "
                                 f"(about {theme.money(self.baseline['spending'] * 3)})."))

        name = QLineEdit()
        name.setPlaceholderText("goal name")
        target = money_box(1000)
        saved = money_box(0)
        when = QDateEdit(date.today().replace(year=date.today().year + 1))
        when.setCalendarPopup(True)
        when.setDisplayFormat("MMM yyyy")
        add = SketchButton("Add goal", primary=True)
        add.clicked.connect(lambda: self._add_goal(name, target, saved, when))

        card.add(label("New goal", "cardTitle"))
        card.add_layout(row(name, label("target", "handText"), target, label("saved so far", "handText"), saved,
                            label("by", "handText"), when, add, None, spacing=10))
        self.content.addWidget(card)

    def _add_goal(self, name, target, saved, when):
        if not name.text().strip():
            QMessageBox.information(self, "LifeOS", "Give the goal a name first.")
            return

        finance.add_goal(name.text().strip(), target.value(), when.date().toPython().isoformat(), saved.value())
        self.refresh()

    def _contribute(self, goal, amount_box):
        if amount_box.value() > 0:
            finance.add_goal_contribution(goal["id"], amount_box.value())
            self.refresh()

    def _remove(self, goal):
        answer = QMessageBox.question(self, "LifeOS", f"Remove the goal “{goal['name']}”?")

        if answer == QMessageBox.Yes:
            finance.delete_goal(goal["id"])
            self.refresh()
