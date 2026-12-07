from datetime import date

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import QCheckBox, QSizePolicy, QWidget

from database import finance
from ui import theme
from ui.paper_page import PaperPage
from ui.sketch import draw_ellipse, ink_pen, seeded
from ui.widgets import ProgressScribble, SketchButton, SketchCard, empty_state, label, note, row


class IndexCard(QWidget):
    """A ruled index card with one purchase written on it."""

    def __init__(self, txn: dict):
        super().__init__()
        self.txn = txn
        self.setMinimumSize(560, 300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(620, 300)

    def paintEvent(self, event):
        txn = self.txn
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rng = seeded("index-card", txn["id"])

        width = min(self.width() - 20, 660)
        card = QRectF((self.width() - width) / 2, 10, width, self.height() - 24)

        # Shadow, card, rules.
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(50, 35, 10, 55))
        painter.drawRect(card.translated(4, 5))
        painter.setBrush(QColor("#FBF8EE"))
        painter.drawRect(card)

        painter.setPen(QPen(QColor(190, 70, 60, 150), 1.4))
        painter.drawLine(QPointF(card.left(), card.top() + 58), QPointF(card.right(), card.top() + 58))
        painter.setPen(QPen(QColor(70, 110, 160, 70), 1))

        y = card.top() + 88

        while y < card.bottom() - 8:
            painter.drawLine(QPointF(card.left(), y), QPointF(card.right(), y))
            y += 30

        left = card.left() + 26
        inner = card.width() - 52

        # Date and category on the header line.
        when = date.fromisoformat(txn["transaction_date"])
        painter.setFont(theme.hand_font(13))
        painter.setPen(theme.PENCIL)
        painter.drawText(QRectF(left, card.top() + 16, inner, 30), Qt.AlignLeft | Qt.AlignVCenter,
                         f"{when:%A, %B} {when.day}, {when.year}")
        painter.drawText(QRectF(left, card.top() + 16, inner, 30), Qt.AlignRight | Qt.AlignVCenter,
                         f"{txn['category']} · {txn['account']}")

        # Merchant and amount.
        painter.setFont(theme.hand_font(30, bold=True))
        painter.setPen(theme.INK)
        painter.drawText(QRectF(left, card.top() + 74, inner * 0.68, 60), Qt.AlignLeft | Qt.AlignVCenter,
                         painter.fontMetrics().elidedText(txn["merchant"], Qt.ElideRight, int(inner * 0.68)))

        amount = theme.money(-txn["amount"], cents=True)
        painter.setFont(theme.hand_font(32, bold=True))
        painter.setPen(theme.RED_INK)
        painter.drawText(QRectF(left, card.top() + 74, inner, 60), Qt.AlignRight | Qt.AlignVCenter, amount)

        metrics = painter.fontMetrics()
        amount_width = metrics.horizontalAdvance(amount)
        draw_ellipse(painter, QPointF(left + inner - amount_width / 2, card.top() + 104),
                     amount_width / 2 + 14, 28, rng, ink_pen(theme.RED_INK, 1.3, 150), passes=1)

        # The bank's original text, small.
        painter.setFont(theme.body_font(10))
        painter.setPen(theme.PENCIL)
        painter.drawText(QRectF(left, card.top() + 142, inner, 26), Qt.AlignLeft | Qt.AlignVCenter,
                         painter.fontMetrics().elidedText(txn["description"], Qt.ElideRight, int(inner)))

        # The question.
        painter.setFont(theme.hand_font(20))
        painter.setPen(theme.BLUE_INK)
        painter.drawText(QRectF(left, card.bottom() - 74, inner, 50), Qt.AlignCenter, "Did I need this?")

        painter.end()


class FlashcardsPage(PaperPage):
    """Sort every purchase into necessary or unnecessary, one card at a time."""

    def __init__(self):
        super().__init__("Flashcards", "one purchase at a time: did I need it, or did I just want it?")

        self.undo_stack = []
        self.skipped = set()
        self.sorted_this_session = 0
        self.last_message = ""
        self.current = None
        self.same_merchant_box = None

        for keys, handler in (
            ("N", lambda: self._answer("need")),
            ("Left", lambda: self._answer("need")),
            ("U", lambda: self._answer("want")),
            ("Right", lambda: self._answer("want")),
            ("S", self._skip),
            ("Down", self._skip),
            ("Ctrl+Z", self._undo),
            ("Backspace", self._undo),
        ):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.activated.connect(handler)

    # ------------------------------------------------------------------

    def build(self):
        remaining = finance.count_unsorted_spending()
        done = finance.count_sorted_spending()
        total = remaining + done

        progress = SketchCard(seed="cards-progress", style="outline")
        progress.add(label(
            f"{done} of {total} purchases sorted · {remaining} to go"
            + (f" · {self.sorted_this_session} this session" if self.sorted_this_session else ""),
            "handText",
        ))
        progress.add(ProgressScribble(done / total if total else 0, theme.BLUE_INK, seed="cards-progress"))
        self.content.addWidget(progress)

        cards = finance.get_unsorted_spending(exclude_ids=self.skipped)
        self.current = cards[0] if cards else None

        if self.current is None:
            if remaining and self.skipped:
                text = f"You skipped {len(self.skipped)} card{'s' if len(self.skipped) != 1 else ''}. "
                button = SketchButton("Show the skipped ones again", primary=True)
                button.clicked.connect(self._reset_skipped)
                self.content.addWidget(empty_state(text))
                self.content.addLayout(row(button, None))
            else:
                self.content.addWidget(empty_state(
                    "All sorted! See how needs and wants add up on the Spending page. "
                    "New purchases from places you've sorted are filed automatically."))
                go = SketchButton("Go to Spending", primary=True)
                go.clicked.connect(lambda: self.navigate("spending"))
                self.content.addLayout(row(go, None))

            self._undo_row()
            return

        self.content.addWidget(IndexCard(self.current))

        others = self.current["same_merchant"]
        self.same_merchant_box = None

        if others:
            self.same_merchant_box = QCheckBox(
                f"Same answer for the other {others} unsorted {self.current['merchant']} purchase"
                f"{'s' if others != 1 else ''} (and future ones)".replace("&", "&&")
            )
            self.same_merchant_box.setChecked(True)
            self.content.addLayout(row(None, self.same_merchant_box, None))

        need = SketchButton("←  Necessary  (N)", primary=True)
        need.clicked.connect(lambda: self._answer("need"))
        skip = SketchButton("Skip  (S)")
        skip.clicked.connect(self._skip)
        want = SketchButton("Unnecessary  (U)  →", primary=True)
        want.clicked.connect(lambda: self._answer("want"))

        for button in (need, want):
            button.setMinimumWidth(200)

        self.content.addLayout(row(None, need, skip, want, None, spacing=24))
        self._undo_row()

    def _undo_row(self):
        undo = SketchButton(f"↶  Undo  (Ctrl+Z)" + (f"  ·  {len(self.undo_stack)} step{'s' if len(self.undo_stack) != 1 else ''}" if self.undo_stack else ""))
        undo.setEnabled(bool(self.undo_stack))
        undo.clicked.connect(self._undo)
        self.content.addLayout(row(None, undo, None))

        if self.last_message:
            message = label(self.last_message, "pencilNote")
            message.setAlignment(Qt.AlignCenter)
            self.content.addWidget(message)

        self.content.addWidget(note(
            "Keys: N or ← necessary · U or → unnecessary · S or ↓ skip · Ctrl+Z or Backspace undo. "
            "Change any single purchase later on the Spending page."))

    # ------------------------------------------------------------------

    def _answer(self, necessity):
        if self.current is None or not self.isVisible():
            return

        whole = self.current["merchant"] if self.same_merchant_box and self.same_merchant_box.isChecked() else None
        record = finance.set_necessity([self.current["id"]], necessity, whole_merchant=whole)
        record["card_id"] = self.current["id"]
        self.undo_stack.append(record)
        self.sorted_this_session += record["count"]

        word = finance.NECESSITY_LABELS[necessity].lower()
        self.last_message = (
            f"{self.current['merchant']}: {word}"
            + (f" (all {record['count']} purchases)" if record["count"] > 1 else "")
            + "."
        )
        self.refresh()

    def _skip(self):
        if self.current is None or not self.isVisible():
            return

        self.skipped.add(self.current["id"])
        self.last_message = f"Skipped {self.current['merchant']}. It'll come back next time."
        self.refresh()

    def _undo(self):
        if not self.undo_stack or not self.isVisible():
            return

        record = self.undo_stack.pop()
        finance.undo_necessity(record)
        self.sorted_this_session -= record["count"]
        self.skipped.discard(record["card_id"])
        self.last_message = f"Undone: {record['count']} purchase{'s' if record['count'] != 1 else ''} back in the pile."
        self.refresh()

    def _reset_skipped(self):
        self.skipped.clear()
        self.last_message = ""
        self.refresh()
