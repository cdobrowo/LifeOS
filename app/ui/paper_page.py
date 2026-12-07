from PySide6.QtCore import QRect
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ui.paper import page_pixmap


class PaperPage(QWidget):
    """
    A torn notebook page lying on the desk.

    Subclasses put their widgets into ``self.content`` inside ``build()``.
    ``refresh()`` clears the page and builds it again from the database,
    and is called each time the page is shown.
    """

    PAGE_MARGIN = 14

    def __init__(self, title: str = "", subtitle: str = ""):
        super().__init__()

        # Set by the main window: jump to another page / tell the
        # window that data changed (to update sidebar badges).
        self.navigate = lambda key, **options: None
        self.data_changed = lambda: None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(
            self.PAGE_MARGIN + 6,
            self.PAGE_MARGIN + 14,
            self.PAGE_MARGIN + 14,
            self.PAGE_MARGIN + 16,
        )

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setObjectName("paperScroll")
        self.scroll.viewport().setAutoFillBackground(False)

        inner = QWidget()
        inner.setObjectName("paperInner")

        self.body = QVBoxLayout(inner)
        self.body.setContentsMargins(78, 26, 40, 40)
        self.body.setSpacing(14)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("pageTitle")

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setObjectName("pageSubtitle")
        self.subtitle_label.setWordWrap(True)

        self.body.addWidget(self.title_label)
        self.body.addWidget(self.subtitle_label)
        self.body.addSpacing(16)

        self.content = QVBoxLayout()
        self.content.setSpacing(18)
        self.body.addLayout(self.content)
        self.body.addStretch()

        self.scroll.setWidget(inner)
        outer.addWidget(self.scroll)

    # --------------------------------------------------------
    # Building
    # --------------------------------------------------------

    def build(self):
        """Fill ``self.content``. Overridden by each page."""

    def refresh(self):
        self.clear_content()
        self.build()

    def clear_content(self):
        _clear_layout(self.content)

    def scroll_to(self, widget):
        """Scroll so the widget's top is near the top of the page."""

        top = widget.mapTo(self.scroll.widget(), widget.rect().topLeft()).y()
        self.scroll.verticalScrollBar().setValue(max(0, top - 20))

    def scroll_to_top(self):
        self.scroll.verticalScrollBar().setValue(0)

    # --------------------------------------------------------
    # Painting
    # --------------------------------------------------------

    def paintEvent(self, event):
        margin = self.PAGE_MARGIN
        area = QRect(margin, margin, self.width() - margin * 2, self.height() - margin * 2)

        painter = QPainter(self)
        painter.drawPixmap(area.topLeft(), page_pixmap(area.width(), area.height()))
        painter.end()


def _clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()

        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            _clear_layout(item.layout())
