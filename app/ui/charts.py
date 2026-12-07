"""
Hand-drawn charts painted with QPainter: horizontal bars for categories,
grouped columns for monthly cash flow and lines for trends/forecasts.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy, QWidget

from ui import theme
from ui.sketch import dashed_line, draw_ellipse, draw_line, draw_rect, hatch, ink_pen, rough_path, seeded


def _nice_max(value: float) -> float:
    if value <= 0:
        return 1.0

    magnitude = 10 ** (len(str(int(value))) - 1)

    for step in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if step * magnitude >= value:
            return step * magnitude

    return value


def _short_money(value: float) -> str:
    sign = "-" if value < 0 else ""
    value = abs(value)

    if value >= 1_000_000:
        return f"{sign}${value / 1_000_000:.1f}M"

    if value >= 10_000:
        return f"{sign}${value / 1000:.0f}k"

    if value >= 1000:
        return f"{sign}${value / 1000:.1f}k"

    return f"{sign}${value:,.0f}"


class _Chart(QWidget):
    """
    Base for the charts. Give on_click a function and the chart becomes
    clickable: it receives the index of the bar (or month) under the mouse,
    which is highlighted while hovered.
    """

    def __init__(self, seed: str, on_click=None, click_hint: str = ""):
        super().__init__()
        self.seed = seed
        self.on_click = on_click
        self.click_hint = click_hint
        self.hovered = None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMouseTracking(bool(on_click))

    def _begin(self):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        return painter, seeded("chart", self.seed, self.width(), self.height())

    # ---- clicking ------------------------------------------------------

    def index_at(self, point) -> int | None:
        return None

    def mouseMoveEvent(self, event):
        if not self.on_click:
            return

        index = self.index_at(event.position())

        if index != self.hovered:
            self.hovered = index
            self.setCursor(Qt.PointingHandCursor if index is not None else Qt.ArrowCursor)
            self.setToolTip(self.click_hint if index is not None else "")
            self.update()

    def leaveEvent(self, event):
        if self.hovered is not None:
            self.hovered = None
            self.update()

    def mouseReleaseEvent(self, event):
        if not self.on_click or event.button() != Qt.LeftButton:
            return

        index = self.index_at(event.position())

        if index is not None:
            self.on_click(index)

    def _hover_mark(self, painter, rect: QRectF):
        """A soft pencil highlight behind the hovered bar or month."""

        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(235, 200, 70, 70))
        painter.drawRoundedRect(rect, 6, 6)
        painter.restore()


# ------------------------------------------------------------
# Horizontal bars
# ------------------------------------------------------------

class HBarChart(_Chart):
    """
    rows: list of dicts with "label", "value" and optional "limit" and "color".
    A limit is drawn as a red dashed line; bars that pass it are outlined in red.
    """

    ROW_HEIGHT = 34

    def __init__(self, rows, seed: str = "bars", label_width: int = 150, on_click=None, click_hint: str = ""):
        super().__init__(seed, on_click, click_hint)
        self.rows = rows
        self.label_width = label_width
        self.setFixedHeight(max(40, len(rows) * self.ROW_HEIGHT + 12))

    def index_at(self, point):
        index = int((point.y() - 6) // self.ROW_HEIGHT)
        return index if 0 <= index < len(self.rows) and point.y() >= 6 else None

    def paintEvent(self, event):
        painter, rng = self._begin()

        if not self.rows:
            painter.end()
            return

        largest = max(max(r["value"], r.get("limit") or 0) for r in self.rows)
        scale_max = _nice_max(largest)

        left = self.label_width
        right = self.width() - 110
        span = max(10, right - left)

        for index, item in enumerate(self.rows):
            top = 6 + index * self.ROW_HEIGHT
            bar_height = self.ROW_HEIGHT - 12
            color = item.get("color") or theme.category_ink(index)
            limit = item.get("limit")
            over = bool(limit) and item["value"] > limit

            if index == self.hovered:
                self._hover_mark(painter, QRectF(2, top - 3, self.width() - 4, self.ROW_HEIGHT - 4))

            painter.setFont(theme.hand_font(12))
            painter.setPen(theme.INK)
            painter.drawText(QRectF(0, top, left - 12, bar_height), Qt.AlignRight | Qt.AlignVCenter, item["label"])

            width = span * item["value"] / scale_max
            bar = QRectF(left, top + 2, max(2, width), bar_height - 4)

            hatch(painter, bar, rng, color, spacing=5, alpha=165)
            draw_rect(painter, bar, rng, ink_pen(theme.RED_INK if over else color, 1.3, 210), passes=1, overshoot=2)

            if limit:
                x = left + span * limit / scale_max
                dashed_line(painter, x, top - 2, x, top + bar_height + 2, rng, ink_pen(theme.RED_INK, 1.4, 200), dash=4, gap=3)

            text = theme.money(item["value"])

            if limit:
                text += f" / {theme.money(limit)}"

            painter.setFont(theme.hand_font(11.5))
            painter.setPen(theme.RED_INK if over else theme.INK)
            painter.drawText(QRectF(bar.right() + 8, top, 200, bar_height), Qt.AlignLeft | Qt.AlignVCenter, text)

        painter.end()


# ------------------------------------------------------------
# Grouped columns
# ------------------------------------------------------------

class ColumnChart(_Chart):
    """
    labels: x labels (e.g. months).
    series: list of (name, values, colour).
    """

    def __init__(self, labels, series, seed: str = "columns", height: int = 260, on_click=None, click_hint: str = ""):
        super().__init__(seed, on_click, click_hint)
        self.labels = labels
        self.series = series
        self.setFixedHeight(height)

    LEGEND_HEIGHT = 26

    def _plot(self):
        return QRectF(58, self.LEGEND_HEIGHT + 8, self.width() - 70, self.height() - self.LEGEND_HEIGHT - 40)

    def index_at(self, point):
        plot = self._plot()

        if not self.labels or not (plot.left() <= point.x() < plot.right()) or point.y() < plot.top():
            return None

        return min(len(self.labels) - 1, int((point.x() - plot.left()) / (plot.width() / len(self.labels))))

    def paintEvent(self, event):
        painter, rng = self._begin()

        if not self.labels:
            painter.end()
            return

        plot = self._plot()

        if self.hovered is not None:
            width = plot.width() / len(self.labels)
            self._hover_mark(painter, QRectF(plot.left() + self.hovered * width + 2, plot.top(), width - 4, plot.height() + 28))

        largest = max((max(values) for _, values, _ in self.series if values), default=0)
        scale_max = _nice_max(largest)

        _axes(painter, plot, rng, scale_max, 0)

        groups = len(self.labels)
        group_width = plot.width() / groups
        bar_width = min(26, group_width * 0.7 / max(1, len(self.series)))

        for g, text in enumerate(self.labels):
            gx = plot.left() + g * group_width + group_width / 2
            start = gx - bar_width * len(self.series) / 2

            for s, (_, values, color) in enumerate(self.series):
                value = values[g]
                height = plot.height() * max(0, value) / scale_max
                bar = QRectF(start + s * bar_width + 1, plot.bottom() - height, bar_width - 3, height)

                if height > 0.5:
                    hatch(painter, bar, rng, color, spacing=4.5, alpha=170)
                    draw_rect(painter, bar, rng, ink_pen(color, 1.2, 210), passes=1, overshoot=1.5)

            painter.setFont(theme.hand_font(10.5))
            painter.setPen(theme.PENCIL)
            painter.drawText(QRectF(gx - group_width / 2, plot.bottom() + 6, group_width, 22), Qt.AlignHCenter | Qt.AlignTop, text)

        _legend(painter, rng, [(name, color, False) for name, _, color in self.series], 58, 4)
        painter.end()


# ------------------------------------------------------------
# Lines
# ------------------------------------------------------------

class LineChart(_Chart):
    """
    labels: x labels; only some are drawn when there are many.
    series: list of (name, values, colour, dashed).
    """

    def __init__(self, labels, series, seed: str = "lines", height: int = 260, fill_first: bool = True):
        super().__init__(seed)
        self.labels = labels
        self.series = series
        self.fill_first = fill_first
        self.setFixedHeight(height)

    def paintEvent(self, event):
        painter, rng = self._begin()

        if len(self.labels) < 2:
            painter.end()
            return

        legend_height = 26
        plot = QRectF(64, legend_height + 8, self.width() - 80, self.height() - legend_height - 40)

        values = [v for _, series_values, _, _ in self.series for v in series_values]
        top = _nice_max(max(values + [0]))
        bottom = -_nice_max(-min(values + [0])) if min(values + [0]) < 0 else 0

        _axes(painter, plot, rng, top, bottom)

        count = len(self.labels)

        def point(index, value):
            x = plot.left() + plot.width() * index / (count - 1)
            y = plot.bottom() - plot.height() * (value - bottom) / (top - bottom)
            return QPointF(x, y)

        for number, (_, series_values, color, dashed) in enumerate(self.series):
            points = [point(i, v) for i, v in enumerate(series_values)]

            if number == 0 and self.fill_first and not dashed:
                area = QPainterPath(QPointF(points[0].x(), plot.bottom()))

                for p in points:
                    area.lineTo(p)

                area.lineTo(QPointF(points[-1].x(), plot.bottom()))
                area.closeSubpath()

                painter.save()
                painter.setClipPath(area)
                hatch(painter, plot, rng, color, spacing=7, alpha=70)
                painter.restore()

            pen = ink_pen(color, 2.0, 230)

            for a, b in zip(points, points[1:]):
                if dashed:
                    dashed_line(painter, a.x(), a.y(), b.x(), b.y(), rng, pen, dash=6, gap=4)
                else:
                    draw_line(painter, a.x(), a.y(), b.x(), b.y(), rng, pen, passes=2, roughness=0.6)

            if count <= 24 and not dashed:
                for p in points:
                    draw_ellipse(painter, p, 3, 3, rng, ink_pen(color, 1.3), passes=1)

        step = max(1, count // 8)
        painter.setFont(theme.hand_font(10.5))
        painter.setPen(theme.PENCIL)

        for index in range(0, count, step):
            x = point(index, bottom).x()
            painter.drawText(QRectF(x - 40, plot.bottom() + 6, 80, 22), Qt.AlignHCenter | Qt.AlignTop, self.labels[index])

        _legend(painter, rng, [(name, color, dashed) for name, _, color, dashed in self.series], 64, 4)
        painter.end()


# ------------------------------------------------------------
# Shared pieces
# ------------------------------------------------------------

def _axes(painter: QPainter, plot: QRectF, rng, top: float, bottom: float):
    pen = ink_pen(theme.INK, 1.4, 200)

    draw_line(painter, plot.left(), plot.top() - 6, plot.left(), plot.bottom() + 2, rng, pen)

    zero_y = plot.bottom() - plot.height() * (0 - bottom) / (top - bottom)
    draw_line(painter, plot.left() - 2, zero_y, plot.right() + 6, zero_y, rng, pen)

    painter.setFont(theme.hand_font(10))

    for fraction in (0.0, 0.5, 1.0):
        value = bottom + (top - bottom) * fraction
        y = plot.bottom() - plot.height() * fraction

        if fraction:
            dashed_line(painter, plot.left(), y, plot.right(), y, rng, ink_pen(theme.PENCIL, 0.8, 70), dash=3, gap=6)

        painter.setPen(theme.PENCIL)
        painter.drawText(QRectF(0, y - 10, plot.left() - 8, 20), Qt.AlignRight | Qt.AlignVCenter, _short_money(value))


def _legend(painter: QPainter, rng, entries, x: float, y: float):
    painter.setFont(theme.hand_font(11))
    metrics = painter.fontMetrics()

    for name, color, dashed in entries:
        pen = ink_pen(color, 2.2)

        if dashed:
            dashed_line(painter, x, y + 11, x + 24, y + 11, rng, pen, dash=5, gap=3)
        else:
            painter.setPen(pen)
            painter.drawPath(rough_path(x, y + 11, x + 24, y + 11, rng, 0.5))

        painter.setPen(theme.INK)
        painter.drawText(QRectF(x + 30, y, 300, 22), Qt.AlignLeft | Qt.AlignVCenter, name)
        x += 30 + metrics.horizontalAdvance(name) + 26
