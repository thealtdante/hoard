"""Crisp pixel-art HOARD wordmark rendered with QPainter (zero font dependencies)."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

_GLYPHS: dict[str, tuple[str, ...]] = {
    "H": (
        "#...#",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ),
    "O": (
        ".###.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ),
    "A": (
        ".###.",
        "#...#",
        "#...#",
        "#####",
        "#...#",
        "#...#",
        "#...#",
    ),
    "R": (
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#..#.",
        "#...#",
        "#...#",
    ),
    "D": (
        "####.",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "####.",
    ),
}


class PixelHoardLogo(QWidget):
    """Monochrome pixel-art HOARD header mark."""

    WORD = "HOARD"
    PIXEL_SIZE = 5
    PIXEL_GAP = 1
    LETTER_GAP_COLS = 2
    PIXEL_COLOR = QColor("#F2F2F2")
    SHADOW_COLOR = QColor("#242424")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._grid = self._build_grid(self.WORD)
        self._rows = len(self._grid)
        self._cols = len(self._grid[0]) if self._rows else 0

        step = self.PIXEL_SIZE + self.PIXEL_GAP
        width = self._cols * step - self.PIXEL_GAP + 2
        height = self._rows * step - self.PIXEL_GAP + 2
        self.setFixedSize(QSize(width, height))
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    @classmethod
    def _build_grid(cls, word: str) -> list[str]:
        rows = ["" for _ in range(7)]
        spacer = "." * cls.LETTER_GAP_COLS
        for idx, ch in enumerate(word):
            glyph = _GLYPHS[ch]
            if idx > 0:
                for r in range(7):
                    rows[r] += spacer
            for r in range(7):
                rows[r] += glyph[r]
        return rows

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(Qt.PenStyle.NoPen)

        step = self.PIXEL_SIZE + self.PIXEL_GAP
        size = self.PIXEL_SIZE

        # Subtle pixel shadow pass
        painter.setBrush(self.SHADOW_COLOR)
        for r, line in enumerate(self._grid):
            for c, cell in enumerate(line):
                if cell == "#":
                    painter.drawRect(QRectF(c * step + 2, r * step + 2, size, size))

        # Crisp foreground pixel blocks
        painter.setBrush(self.PIXEL_COLOR)
        for r, line in enumerate(self._grid):
            for c, cell in enumerate(line):
                if cell == "#":
                    painter.drawRect(QRectF(c * step, r * step, size, size))
