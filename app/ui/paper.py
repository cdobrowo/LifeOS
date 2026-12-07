"""
Painted paper surfaces: the desk behind the pages, the torn papyrus page
itself and the kraft-paper notebook cover used by the sidebar.

Textures are generated once per size and cached as pixmaps.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)

from ui import theme
from ui.sketch import seeded


_CACHE: dict = {}


def _cached(key, builder):
    pixmap = _CACHE.get(key)

    if pixmap is None:
        if len(_CACHE) > 24:
            _CACHE.clear()

        pixmap = builder()
        _CACHE[key] = pixmap

    return pixmap


# ------------------------------------------------------------
# Texture helpers
# ------------------------------------------------------------

def _fibers(painter: QPainter, width: int, height: int, rng, color: QColor, density: float, vertical_share: float = 0.35):
    """Papyrus is woven from strips, so it has long fibres in both directions."""

    count = int(width * height / density)

    for _ in range(count):
        vertical = rng.random() < vertical_share
        length = rng.uniform(25, 160)
        x = rng.uniform(-20, width)
        y = rng.uniform(-20, height)
        drift = rng.uniform(-2.5, 2.5)

        fibre = QColor(color)
        fibre.setAlpha(rng.randint(8, 26 if not vertical else 16))

        pen = QPen(fibre, rng.uniform(0.5, 1.8))
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)

        if vertical:
            painter.drawLine(QPointF(x, y), QPointF(x + drift, y + length))
        else:
            painter.drawLine(QPointF(x, y), QPointF(x + length, y + drift))


def _speckles(painter: QPainter, width: int, height: int, rng, color: QColor, density: float):
    painter.setPen(Qt.NoPen)

    for _ in range(int(width * height / density)):
        speck = QColor(color)
        speck.setAlpha(rng.randint(20, 70))
        painter.setBrush(speck)
        radius = rng.uniform(0.3, 1.2)
        painter.drawEllipse(QPointF(rng.uniform(0, width), rng.uniform(0, height)), radius, radius)


def _blotches(painter: QPainter, width: int, height: int, rng, color: QColor, count: int):
    """Soft darker patches, like aged paper."""

    painter.setPen(Qt.NoPen)

    for _ in range(count):
        center = QPointF(rng.uniform(0, width), rng.uniform(0, height))
        radius = rng.uniform(60, 240)
        tone = QColor(color)
        tone.setAlpha(rng.randint(10, 26))

        gradient = QRadialGradient(center, radius)
        gradient.setColorAt(0, tone)
        tone.setAlpha(0)
        gradient.setColorAt(1, tone)

        painter.setBrush(QBrush(gradient))
        painter.drawEllipse(center, radius, radius)


def _vignette(painter: QPainter, rect: QRectF, strength: int):
    gradient = QRadialGradient(rect.center(), max(rect.width(), rect.height()) * 0.75)
    gradient.setColorAt(0.55, QColor(80, 55, 20, 0))
    gradient.setColorAt(1.0, QColor(80, 55, 20, strength))
    painter.fillRect(rect, QBrush(gradient))


# ------------------------------------------------------------
# Desk
# ------------------------------------------------------------

def desk_pixmap(width: int, height: int) -> QPixmap:
    def build():
        pixmap = QPixmap(max(1, width), max(1, height))
        pixmap.fill(theme.DESK)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("desk", width, height)

        _blotches(painter, width, height, rng, QColor("#5A4528"), 10)
        _fibers(painter, width, height, rng, QColor("#4A3820"), 700, 0.1)
        _speckles(painter, width, height, rng, QColor("#3A2A15"), 500)
        _vignette(painter, QRectF(0, 0, width, height), 90)

        painter.end()
        return pixmap

    return _cached(("desk", width, height), build)


# ------------------------------------------------------------
# Torn notebook page
# ------------------------------------------------------------

def _torn_outline(rect: QRectF, rng) -> QPolygonF:
    """Rough edges everywhere and a properly ripped top edge."""

    points = []
    left, top, right, bottom = rect.left(), rect.top(), rect.right(), rect.bottom()

    x = left

    while x < right:
        points.append(QPointF(x, top + rng.uniform(0, 7)))
        x += rng.uniform(4, 11)

    points.append(QPointF(right, top + rng.uniform(0, 5)))

    y = top

    while y < bottom:
        points.append(QPointF(right - rng.uniform(0, 1.8), y))
        y += rng.uniform(14, 30)

    x = right

    while x > left:
        points.append(QPointF(x, bottom - rng.uniform(0, 2.2)))
        x -= rng.uniform(14, 30)

    y = bottom

    while y > top:
        points.append(QPointF(left + rng.uniform(0, 1.8), y))
        y -= rng.uniform(14, 30)

    return QPolygonF(points)


def page_pixmap(width: int, height: int, ruled: bool = True) -> QPixmap:
    def build():
        pixmap = QPixmap(max(1, width), max(1, height))
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("page", width, height)

        page = QRectF(6, 4, width - 14, height - 14)
        outline = _torn_outline(page, rng)

        # Shadow cast on the desk.
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(40, 25, 10, 70))
        painter.drawPolygon(outline.translated(5, 6))

        # Paper body.
        gradient = QLinearGradient(page.topLeft(), page.bottomRight())
        gradient.setColorAt(0, theme.PAPER_LIGHT)
        gradient.setColorAt(0.5, theme.PAPER)
        gradient.setColorAt(1, theme.PAPER_DARK)
        painter.setBrush(QBrush(gradient))
        painter.drawPolygon(outline)

        clip = QPainterPath()
        clip.addPolygon(outline)
        painter.setClipPath(clip)

        _blotches(painter, width, height, rng, QColor("#8A6A35"), 9)
        _fibers(painter, width, height, rng, QColor("#7A5A2A"), 520)
        _speckles(painter, width, height, rng, QColor("#5A4020"), 900)

        if ruled:
            painter.setPen(QPen(theme.RULE, 1))

            y = page.top() + 118

            while y < page.bottom() - 10:
                painter.drawLine(QPointF(page.left(), y), QPointF(page.right(), y))
                y += 30

            painter.setPen(QPen(theme.MARGIN, 1.2))
            painter.drawLine(QPointF(page.left() + 66, page.top()), QPointF(page.left() + 66, page.bottom()))
            painter.setPen(QPen(theme.MARGIN, 0.6))
            painter.drawLine(QPointF(page.left() + 70, page.top()), QPointF(page.left() + 70, page.bottom()))

        # Faint coffee-cup ring in a corner.
        ring_center = QPointF(page.right() - rng.uniform(90, 160), page.bottom() - rng.uniform(80, 140))
        ring = QColor(120, 80, 30, 26)

        for offset in range(3):
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(ring, 2.4 - offset * 0.6))
            radius = 46 + offset * 1.5 + rng.uniform(-1, 1)
            painter.drawEllipse(ring_center, radius, radius * rng.uniform(0.95, 1.02))

        # Hole punches along the margin.
        for fraction in (0.18, 0.5, 0.82):
            center = QPointF(page.left() + 26, page.top() + page.height() * fraction)
            painter.setPen(QPen(QColor(90, 70, 40, 90), 1))
            painter.setBrush(theme.DESK.darker(115))
            painter.drawEllipse(center, 8, 8)

        _vignette(painter, page, 60)

        painter.setClipping(False)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(110, 85, 50, 120), 1))
        painter.drawPolygon(outline)

        painter.end()
        return pixmap

    return _cached(("page", width, height, ruled), build)


# ------------------------------------------------------------
# Kraft notebook cover (sidebar)
# ------------------------------------------------------------

def kraft_pixmap(width: int, height: int) -> QPixmap:
    def build():
        pixmap = QPixmap(max(1, width), max(1, height))
        pixmap.fill(theme.KRAFT)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("kraft", width, height)

        _blotches(painter, width, height, rng, QColor("#6A4A20"), 6)
        _fibers(painter, width, height, rng, QColor("#5A3E18"), 260, 0.05)
        _speckles(painter, width, height, rng, QColor("#3A2810"), 300)

        # Spiral binding down the right edge.
        x = width - 12
        y = 22.0

        while y < height - 10:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(45, 30, 15, 150))
            painter.drawEllipse(QPointF(x, y), 4.5, 4.5)

            pen = QPen(QColor("#8D8D8D"), 2.6)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(x - 3, y - 7, 18, 12), 200 * 16, 200 * 16)
            painter.setPen(QPen(QColor(255, 255, 255, 90), 1))
            painter.drawArc(QRectF(x - 2, y - 6, 16, 10), 230 * 16, 120 * 16)

            y += 26

        _vignette(painter, QRectF(0, 0, width, height), 80)

        painter.end()
        return pixmap

    return _cached(("kraft", width, height), build)
