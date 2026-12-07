from ui.paper_page import PaperPage
from ui.widgets import empty_state


class InvestmentsPage(PaperPage):
    """
    Holdings and performance. Not in the sidebar yet: it needs the
    Webull / Vanguard / Transamerica / Coinbase importers first.
    Until then, investment balances are entered on the Overview page.
    """

    def __init__(self):
        super().__init__("Investments", "portfolio and holdings")

    def build(self):
        self.content.addWidget(empty_state("Coming once the brokerage importers are built."))
