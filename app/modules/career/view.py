from ui.paper_page import PaperPage
from ui.widgets import empty_state


class CareerPage(PaperPage):
    def __init__(self):
        super().__init__("Career", "job applications, salary history and skills")

    def build(self):
        self.content.addWidget(empty_state("A blank page for now. Career tracking comes after the money pages (see the roadmap in the README)."))
