from ui.paper_page import PaperPage
from ui.widgets import empty_state


class TasksPage(PaperPage):
    def __init__(self):
        super().__init__("Tasks", "to-dos and habits")

    def build(self):
        self.content.addWidget(empty_state("A blank page for now. Tasks come after the money pages (see the roadmap in the README)."))
