"""
Reusable notebook widgets: sketched cards, sticky notes, buttons,
stat blocks and progress scribbles.
"""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui import theme
from ui.sketch import draw_ellipse, draw_rect, hatch, highlight, ink_pen, seeded


# ------------------------------------------------------------
# Cards
# ------------------------------------------------------------

class SketchCard(QFrame):
    """
    A scrap of paper taped onto the page, with a sketched border.

    style: "scrap" (lighter paper + tape), "outline" (border only)
           or "sticky" (yellow sticky note).
    """

    def __init__(self, title: str = "", subtitle: str = "", style: str = "scrap", seed=None):
        super().__init__()

        self.style_name = style
        self.seed = seed if seed is not None else title or id(self)

        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(22, 22 if style != "outline" else 16, 22, 18)
        self.layout_.setSpacing(8)
        self.layout_.setAlignment(Qt.AlignTop)

        if title:
            label = QLabel(title)
            label.setObjectName("cardTitle")
            self.layout_.addWidget(label)

        if subtitle:
            label = QLabel(subtitle)
            label.setObjectName("cardSubtitle")
            label.setWordWrap(True)
            self.layout_.addWidget(label)

    def add(self, widget: QWidget):
        self.layout_.addWidget(widget)
        return widget

    def add_layout(self, layout):
        self.layout_.addLayout(layout)
        return layout

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("card", self.seed, self.width(), self.height())

        rect = QRectF(self.rect()).adjusted(5, 7, -6, -6)

        if self.style_name == "sticky":
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(60, 40, 10, 45))
            painter.drawRect(rect.translated(3, 4))
            painter.setBrush(theme.STICKY)
            painter.drawRect(rect)
            painter.setBrush(QColor(255, 255, 255, 40))
            painter.drawRect(QRectF(rect.left(), rect.top(), rect.width(), 16))

        elif self.style_name == "scrap":
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(60, 40, 10, 30))
            painter.drawRect(rect.translated(2, 3))
            paper = QColor(theme.PAPER_LIGHT)
            paper.setAlpha(225)
            painter.setBrush(paper)
            painter.drawRect(rect)
            draw_rect(painter, rect, rng, ink_pen(theme.PENCIL, 1.1, 150), passes=1, overshoot=2)
            self._tape(painter, rect, rng)

        else:
            draw_rect(painter, rect, rng, ink_pen(theme.INK, 1.3, 190))

        painter.end()

    @staticmethod
    def _tape(painter: QPainter, rect: QRectF, rng):
        width = min(90, rect.width() * 0.3)
        cx = rect.center().x() + rng.uniform(-rect.width() * 0.25, rect.width() * 0.25)
        tilt = rng.uniform(-5, 5)
        top = rect.top() - 7

        tape = QPolygonF([
            QPointF(cx - width / 2, top + tilt * 0.3),
            QPointF(cx + width / 2, top - tilt * 0.3),
            QPointF(cx + width / 2 + 2, top + 18 - tilt * 0.3),
            QPointF(cx - width / 2 - 1, top + 18 + tilt * 0.3),
        ])

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(235, 225, 190, 165))
        painter.drawPolygon(tape)


# ------------------------------------------------------------
# Text helpers
# ------------------------------------------------------------

def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text)

    if name:
        widget.setObjectName(name)

    widget.setWordWrap(wrap)
    return widget


def note(text: str) -> QLabel:
    """Small pencil-grey handwritten aside."""

    return label(text, "pencilNote", wrap=True)


def empty_state(text: str) -> QLabel:
    widget = label(text, "emptyState", wrap=True)
    widget.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    return widget


class Stat(QWidget):
    """A labelled number, written large in ink."""

    def __init__(self, caption: str, value: str, detail: str = "", tone: str = "ink"):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(label(caption.upper(), "statCaption"))

        value_label = label(value, "statValue")
        value_label.setProperty("tone", tone)
        layout.addWidget(value_label)

        if detail:
            layout.addWidget(label(detail, "statDetail"))


# ------------------------------------------------------------
# Buttons
# ------------------------------------------------------------

class SketchButton(QPushButton):
    """A button drawn as a sketched box. primary=True adds a hatched fill."""

    def __init__(self, text: str, primary: bool = False):
        super().__init__(text)

        self.primary = primary
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(theme.hand_font(13))
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.setObjectName("sketchButton")

    def sizeHint(self):
        metrics = self.fontMetrics()
        return QSize(metrics.horizontalAdvance(self.text()) + 40, metrics.height() + 20)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("button", self.text(), self.width())

        rect = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        enabled = self.isEnabled()
        ink = theme.BLUE_INK if self.primary else theme.INK

        if not enabled:
            ink = theme.PENCIL

        if self.primary and enabled:
            hatch(painter, rect, seeded("button-fill", self.text()), theme.BLUE_INK, spacing=5, alpha=55)

        if self.underMouse() and enabled:
            painter.fillRect(rect, QColor(250, 214, 70, 70))

        if self.isDown():
            rect.translate(1, 1)

        draw_rect(painter, rect, rng, ink_pen(ink, 1.5, 220 if enabled else 110), overshoot=2.5)

        painter.setPen(ink)
        painter.setFont(self.font())
        painter.drawText(rect, Qt.AlignCenter, self.text())
        painter.end()

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)


class NavButton(QPushButton):
    """Sidebar entry: handwritten, highlighted when active, optional circled count."""

    def __init__(self, text: str):
        super().__init__(text)

        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(theme.hand_font(16))
        self.setMinimumHeight(40)
        self.badge = 0

    def set_badge(self, count: int):
        self.badge = count
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("nav", self.text())

        metrics = self.fontMetrics()
        text_width = metrics.horizontalAdvance(self.text())
        x = 14
        baseline_mid = self.height() / 2

        if self.isChecked():
            highlight(painter, x - 6, x + text_width + 8, baseline_mid + 2, rng, theme.HIGHLIGHT, 20)
        elif self.underMouse():
            pen = ink_pen(theme.INK, 1.2, 140)
            painter.setPen(pen)
            painter.drawLine(QPointF(x, baseline_mid + 12), QPointF(x + text_width, baseline_mid + 13))

        painter.setFont(self.font())
        painter.setPen(theme.INK)
        painter.drawText(QRectF(x, 0, self.width() - x, self.height()), Qt.AlignVCenter | Qt.AlignLeft, self.text())

        if self.badge:
            center = QPointF(x + text_width + 22, baseline_mid)
            draw_ellipse(painter, center, 12, 10, seeded("badge", self.text()), ink_pen(theme.RED_INK, 1.4), passes=1)
            painter.setFont(theme.hand_font(10, bold=True))
            painter.setPen(theme.RED_INK)
            painter.drawText(QRectF(center.x() - 12, center.y() - 10, 24, 20), Qt.AlignCenter, str(self.badge))

        painter.end()

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)


# ------------------------------------------------------------
# Progress
# ------------------------------------------------------------

class ProgressScribble(QWidget):
    """A sketched bar filled with pencil hatching; turns red past 100%."""

    def __init__(self, fraction: float, color: QColor = None, seed=""):
        super().__init__()

        self.fraction = max(0.0, fraction)
        self.color = color or theme.GREEN_INK
        self.seed = seed
        self.setMinimumHeight(22)
        self.setMaximumHeight(22)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("progress", self.seed, self.width())

        outline = QRectF(self.rect()).adjusted(3, 4, -3, -4)
        filled = QRectF(outline)
        filled.setWidth(outline.width() * min(1.0, self.fraction))

        over = self.fraction > 1.0
        color = theme.RED_INK if over else self.color

        hatch(painter, filled, rng, color, spacing=4.5, alpha=170)
        draw_rect(painter, outline, rng, ink_pen(theme.INK, 1.2, 170), passes=1, overshoot=2)
        painter.end()


def row(*widgets, spacing: int = 18, stretch_last: bool = False) -> QHBoxLayout:
    layout = QHBoxLayout()
    layout.setSpacing(spacing)
    layout.setContentsMargins(0, 0, 0, 0)

    for widget in widgets:
        if isinstance(widget, int):
            layout.addSpacing(widget)
        elif widget is None:
            layout.addStretch()
        elif isinstance(widget, QWidget):
            layout.addWidget(widget)
        else:
            layout.addLayout(widget)

    if stretch_last:
        layout.addStretch()

    return layout
