"""
Shared look-and-feel for LifeOS: the "scrap paper notebook" theme.

Colours are inks and papers rather than UI colours: everything on a page
should look like it was written or drawn on papyrus-toned paper.
"""

from functools import lru_cache

from PySide6.QtGui import QColor, QFont, QFontDatabase


# ------------------------------------------------------------
# Papers
# ------------------------------------------------------------

PAPER = QColor("#EFE3C6")
PAPER_LIGHT = QColor("#F6EDD6")
PAPER_DARK = QColor("#D8C59C")
DESK = QColor("#A88E66")
KRAFT = QColor("#C2A574")
STICKY = QColor("#F4E28C")

# ------------------------------------------------------------
# Inks
# ------------------------------------------------------------

INK = QColor("#2E2A26")
PENCIL = QColor("#6A6258")
BLUE_INK = QColor("#2F4B7C")
RED_INK = QColor("#A63A2B")
GREEN_INK = QColor("#3C6B3F")
RULE = QColor(70, 110, 160, 42)
MARGIN = QColor(190, 70, 60, 85)
HIGHLIGHT = QColor(250, 214, 70, 130)

# Muted inks used to tell spending categories apart in charts.
CATEGORY_INKS = [
    QColor("#2F4B7C"),
    QColor("#A63A2B"),
    QColor("#3C6B3F"),
    QColor("#8A5A2B"),
    QColor("#6B4C7A"),
    QColor("#2E7373"),
    QColor("#9A7B1F"),
    QColor("#7A3E55"),
    QColor("#4F5D2F"),
    QColor("#5C5C5C"),
]


def category_ink(index: int) -> QColor:
    return CATEGORY_INKS[index % len(CATEGORY_INKS)]


# ------------------------------------------------------------
# Fonts
#
# Handwriting faces that ship with Windows come first, then
# common macOS / Linux equivalents.
# ------------------------------------------------------------

_HAND_FAMILIES = (
    "Ink Free",
    "Segoe Print",
    "Bradley Hand",
    "Comic Neue",
    "Comic Sans MS",
    "Marker Felt",
)

_BODY_FAMILIES = (
    "Segoe UI",
    "Helvetica Neue",
    "Noto Sans",
    "Arial",
)


def _first_available(candidates):
    available = set(QFontDatabase.families())

    for family in candidates:
        if family in available:
            return family

    return candidates[-1]


@lru_cache(maxsize=1)
def hand_family() -> str:
    return _first_available(_HAND_FAMILIES)


@lru_cache(maxsize=1)
def body_family() -> str:
    return _first_available(_BODY_FAMILIES)


def hand_font(size: float, bold: bool = False) -> QFont:
    font = QFont(hand_family())
    font.setPointSizeF(size)
    font.setBold(bold)
    return font


def body_font(size: float, bold: bool = False) -> QFont:
    font = QFont(body_family())
    font.setPointSizeF(size)
    font.setBold(bold)
    return font


# ------------------------------------------------------------
# Formatting
# ------------------------------------------------------------

def money(value, cents: bool = False, signed: bool = False) -> str:
    value = float(value or 0)

    text = f"${abs(value):,.2f}" if cents else f"${abs(value):,.0f}"

    if value < 0:
        return f"-{text}"

    if signed and value > 0:
        return f"+{text}"

    return text


def month_label(month: str, short: bool = False) -> str:
    """'2026-08' -> 'August 2026' (or 'Aug' when short)."""

    from datetime import date

    year, mon = (int(part) for part in month.split("-"))
    value = date(year, mon, 1)

    return value.strftime("%b") if short else value.strftime("%B %Y")
