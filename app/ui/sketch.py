"""
Hand-drawn drawing primitives.

Every line is drawn as a slightly wobbly curve, usually twice, so shapes
look sketched in pen or pencil. Randomness is seeded from stable values
so a widget looks the same on every repaint instead of shimmering.
"""

import math
import random
import zlib

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen


def seeded(*parts) -> random.Random:
    key = "|".join(str(part) for part in parts)
    return random.Random(zlib.crc32(key.encode("utf-8")))


def ink_pen(color: QColor, width: float = 1.4, alpha: int | None = None) -> QPen:
    color = QColor(color)

    if alpha is not None:
        color.setAlpha(alpha)

    pen = QPen(color, width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def rough_path(x1, y1, x2, y2, rng: random.Random, roughness: float = 1.0) -> QPainterPath:
    """A single wobbly stroke from (x1, y1) to (x2, y2)."""

    length = math.hypot(x2 - x1, y2 - y1)
    wobble = min(roughness * 1.8, 0.5 + length * 0.025) if length else 0

    def jitter(scale=1.0):
        return rng.uniform(-wobble, wobble) * scale

    # Unit normal, used to bow the stroke sideways.
    if length:
        nx, ny = -(y2 - y1) / length, (x2 - x1) / length
    else:
        nx, ny = 0, 0

    bow = rng.uniform(-wobble, wobble) * 1.2

    def along(t):
        return (
            x1 + (x2 - x1) * t + nx * bow + jitter(0.6),
            y1 + (y2 - y1) * t + ny * bow + jitter(0.6),
        )

    c1 = along(rng.uniform(0.25, 0.45))
    c2 = along(rng.uniform(0.55, 0.75))

    path = QPainterPath(QPointF(x1 + jitter(0.5), y1 + jitter(0.5)))
    path.cubicTo(QPointF(*c1), QPointF(*c2), QPointF(x2 + jitter(0.5), y2 + jitter(0.5)))
    return path


def draw_line(painter: QPainter, x1, y1, x2, y2, rng, pen: QPen, passes: int = 2, roughness: float = 1.0):
    painter.save()
    painter.setBrush(Qt.NoBrush)

    for index in range(passes):
        stroke = QPen(pen)

        if index:
            color = QColor(stroke.color())
            color.setAlpha(int(color.alpha() * 0.6))
            stroke.setColor(color)
            stroke.setWidthF(max(0.6, stroke.widthF() * 0.7))

        painter.setPen(stroke)
        painter.drawPath(rough_path(x1, y1, x2, y2, rng, roughness))

    painter.restore()


def draw_rect(painter: QPainter, rect: QRectF, rng, pen: QPen, passes: int = 2,
              roughness: float = 1.0, overshoot: float = 3.0):
    """Four sketched sides whose ends overshoot the corners a little."""

    left, top, right, bottom = rect.left(), rect.top(), rect.right(), rect.bottom()

    def over():
        return rng.uniform(0, overshoot)

    draw_line(painter, left - over(), top, right + over(), top, rng, pen, passes, roughness)
    draw_line(painter, right, top - over(), right, bottom + over(), rng, pen, passes, roughness)
    draw_line(painter, right + over(), bottom, left - over(), bottom, rng, pen, passes, roughness)
    draw_line(painter, left, bottom + over(), left, top - over(), rng, pen, passes, roughness)


def draw_ellipse(painter: QPainter, center: QPointF, rx: float, ry: float, rng, pen: QPen, passes: int = 2):
    """A loop drawn in one stroke that overlaps where it starts, like a pen circle."""

    painter.save()
    painter.setBrush(Qt.NoBrush)
    painter.setPen(pen)

    for _ in range(passes):
        start = rng.uniform(0, math.tau)
        sweep = math.tau + rng.uniform(0.2, 0.6)
        steps = 28
        path = QPainterPath()

        for step in range(steps + 1):
            angle = start + sweep * step / steps
            wobble = 1 + rng.uniform(-0.06, 0.06)
            point = QPointF(
                center.x() + math.cos(angle) * rx * wobble,
                center.y() + math.sin(angle) * ry * wobble,
            )

            if step == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)

        painter.drawPath(path)

    painter.restore()


def hatch(painter: QPainter, rect: QRectF, rng, color: QColor, spacing: float = 6.0,
          width: float = 1.1, alpha: int = 150, angle_deg: float = 60.0):
    """Fill a rectangle with loose diagonal pencil strokes."""

    if rect.width() <= 0 or rect.height() <= 0:
        return

    painter.save()
    painter.setClipRect(rect.adjusted(-1, -1, 1, 1))

    pen = ink_pen(color, width, alpha)
    painter.setPen(pen)

    rise = rect.height() / math.tan(math.radians(angle_deg))
    x = rect.left() - rise

    while x < rect.right() + spacing:
        jitter = rng.uniform(-1.2, 1.2)
        painter.drawPath(
            rough_path(
                x + jitter,
                rect.bottom() + 2,
                x + rise + jitter,
                rect.top() - 2,
                rng,
                0.6,
            )
        )
        x += spacing * rng.uniform(0.8, 1.2)

    painter.restore()


def highlight(painter: QPainter, x1: float, x2: float, y: float, rng, color: QColor, thickness: float = 12):
    """A highlighter swipe behind text."""

    painter.save()
    pen = QPen(color, thickness)
    pen.setCapStyle(Qt.FlatCap)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawPath(rough_path(x1, y + rng.uniform(-1, 1), x2, y + rng.uniform(-1.5, 1.5), rng, 0.8))
    painter.restore()


def dashed_line(painter: QPainter, x1, y1, x2, y2, rng, pen: QPen, dash: float = 7, gap: float = 5):
    length = math.hypot(x2 - x1, y2 - y1)

    if not length:
        return

    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    position = 0.0

    while position < length:
        end = min(length, position + dash)
        draw_line(
            painter,
            x1 + ux * position,
            y1 + uy * position,
            x1 + ux * end,
            y1 + uy * end,
            rng,
            pen,
            passes=1,
            roughness=0.5,
        )
        position = end + gap
