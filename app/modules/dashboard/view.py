from datetime import date, datetime

from PySide6.QtWidgets import QGridLayout, QHBoxLayout

from database import finance
from database.database import get_setting
from imports.schedule import get_import_attention_count
from ui import theme
from ui.paper_page import PaperPage
from ui.widgets import ProgressScribble, SketchButton, SketchCard, Stat, empty_state, label, note, row


def greeting(name: str) -> str:
    hour = datetime.now().hour
    part = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
    return f"Good {part}, {name}." if name else f"Good {part}."


class DashboardPage(PaperPage):
    """Today's notebook entry: where the money stands and what needs doing."""

    def __init__(self):
        super().__init__()

    def build(self):
        name = get_setting("display_name", "")
        self.title_label.setText(greeting(name))
        self.subtitle_label.setText(date.today().strftime("%A, %B %d, %Y").replace(" 0", " "))

        if not finance.get_transaction_count():
            self._welcome()
            return

        month = finance.latest_month()
        start, end = finance.month_bounds(month)
        overview = finance.get_financial_overview()
        flow = {row["month"]: row for row in finance.get_monthly_cash_flow()}
        this_month = flow.get(month, {"income": 0, "expenses": 0, "invested": 0, "net_cash_flow": 0})
        budgets = finance.get_budget_status(month)
        planned = sum(r["budget"] for r in budgets)
        spent = sum(r["spent"] for r in budgets)

        # ---- snapshot ------------------------------------------------
        through = finance.data_through()
        caption = theme.month_label(month)

        if through and through.strftime("%Y-%m") == month and through < date.today():
            caption += f": statements run through {through:%b} {through.day}, so this month is partial"

        snapshot = SketchCard("Snapshot", caption, seed="dash-snapshot")
        grid = QGridLayout()
        grid.setHorizontalSpacing(40)
        grid.setVerticalSpacing(14)

        left = this_month["net_cash_flow"]
        grid.addWidget(Stat("Spent", theme.money(this_month["expenses"]),
                            f"of {theme.money(planned)} budgeted" if planned else ""), 0, 0)
        grid.addWidget(Stat("Came in", theme.money(this_month["income"]), tone="blue"), 0, 1)
        grid.addWidget(Stat("Left over", theme.money(left, signed=True),
                            "income minus spending", tone="good" if left >= 0 else "warn"), 0, 2)
        grid.addWidget(Stat("Invested", theme.money(this_month["invested"]),
                            "moved to investing", tone="good" if this_month["invested"] > 0 else "ink"), 0, 3)
        snapshot.add_layout(grid)

        if planned:
            snapshot.add(note(f"Budget used: {spent / planned:.0%}"))
            snapshot.add(ProgressScribble(spent / planned, seed="dash-budget"))

        self.content.addWidget(snapshot)

        # ---- notes + to-do side by side -------------------------------
        columns = QHBoxLayout()
        columns.setSpacing(24)

        notes_card = SketchCard("Notes to self", "what the numbers are saying", style="sticky", seed="dash-notes")
        insights = finance.get_insights(month)

        if insights:
            for item in insights[:6]:
                text = label(f"• {item['text']}", "insight", wrap=True)
                text.setProperty("tone", item["tone"])
                notes_card.add(text)
        else:
            notes_card.add(label("Nothing stands out. Steady month.", "insight", wrap=True))

        columns.addWidget(notes_card, 3)

        todo = SketchCard("To do", seed="dash-todo")
        due = get_import_attention_count()
        uncategorized = finance.get_uncategorized_count()

        todo.add(label(("☐" if due else "☑") + f"  Import new statements ({due} due)" if due
                       else "☑  Statements are up to date", "handText", wrap=True))
        todo.add(label(("☐" if uncategorized else "☑") +
                       (f"  Sort {uncategorized} uncategorized transaction{'s' if uncategorized != 1 else ''}" if uncategorized
                        else "  Every transaction has a category"), "handText", wrap=True))
        todo.add(label("☐  Check this month's budget", "handText", wrap=True))
        todo.add(label("☐  Move something toward a goal", "handText", wrap=True))
        download = SketchButton("Download statements", primary=True)
        download.clicked.connect(lambda: self.window().start_download())
        sort = SketchButton("Sort spending")
        sort.clicked.connect(lambda: self.navigate("spending"))
        todo.add_layout(row(download, sort, None))

        columns.addWidget(todo, 2)
        self.content.addLayout(columns)

        # ---- net worth ---------------------------------------------------
        worth = SketchCard("Where I stand", seed="dash-worth")
        worth.add_layout(row(
            Stat("Net worth", theme.money(overview["net_worth"]), tone="blue"),
            Stat("Cash", theme.money(overview["cash"])),
            Stat("Investments", theme.money(overview["investments"])),
            Stat("Debt", theme.money(overview["liabilities"]), tone="warn" if overview["liabilities"] else "ink"),
            None,
            spacing=40,
        ))
        worth.add(note("Balances come from bank imports and the balances you write in on the Overview page."))
        self.content.addWidget(worth)

    def _welcome(self):
        card = SketchCard("Start here", "a blank notebook, ready for your money", seed="welcome")
        card.add(label(
            "1.  Download your checking account and credit card transactions as CSV files "
            "(online banking → transactions → download / export).",
            "handText", wrap=True))
        card.add(label("2.  Import them on the Imports page. Nothing leaves this computer.", "handText", wrap=True))
        card.add(label("3.  Sort anything uncategorized, set a monthly budget, and add a goal.", "handText", wrap=True))
        button = SketchButton("Import my first statement", primary=True)
        button.clicked.connect(lambda: self.navigate("imports"))
        card.add_layout(row(button, None))
        self.content.addWidget(card)

        if not get_setting("display_name"):
            self.content.addWidget(empty_state("Tip: put your name in Settings and this page will greet you."))
