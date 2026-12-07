from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QButtonGroup,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from imports.schedule import get_import_attention_count
from ui.paper import kraft_pixmap
from ui.widgets import NavButton


class Sidebar(QWidget):
    """
    The kraft-paper notebook cover with section tabs.

    sections: list of (heading or None, [(key, label), ...])
    """

    def __init__(self, sections):
        super().__init__()

        self.setFixedWidth(230)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 30, 34, 26)
        layout.setSpacing(2)

        title = QLabel("LifeOS")
        title.setObjectName("sidebarTitle")

        subtitle = QLabel("my money notebook")
        subtitle.setObjectName("sidebarSubtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(26)

        self.buttons = {}
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)

        for heading, entries in sections:
            if heading == "-":
                layout.addStretch()
                heading = None

            if heading:
                caption = QLabel(heading)
                caption.setObjectName("sidebarHeading")
                layout.addSpacing(12)
                layout.addWidget(caption)

            for key, text in entries:
                button = NavButton(text)
                self.group.addButton(button)
                self.buttons[key] = button
                layout.addWidget(button)

        self.update_import_badge()

    def update_import_badge(self):
        button = self.buttons.get("imports")

        if button is not None:
            button.set_badge(get_import_attention_count())

    def set_active(self, key):
        button = self.buttons.get(key)

        if button is not None:
            button.setChecked(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, kraft_pixmap(self.width(), self.height()))
        painter.end()
