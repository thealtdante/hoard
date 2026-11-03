"""Bold 3D-extruded pixel-art HOARD wordmark with shimmer and reactive states."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

_GLYPHS: dict[str, tuple[str, ...]] = {
    "H": (
        "##...##",
        "##...##",
        "##...##",
        "#######",
        "##...##",
        "##...##",
        "##...##",
    ),
    "O": (
        ".#####.",
        "##...##",
        "##...##",
        "##...##",
        "##...##",
        "##...##",
        ".#####.",
    ),
    "A": (
        "..###..",
        ".#####.",
        "##...##",
        "##...##",
        "#######",
        "##...##",
        "##...##",
    ),
    "R": (
        "######.",
        "##...##",
        "##...##",
        "######.",
        "##..##.",
        "##...##",
        "##...##",
    ),
    "D": (
        "#####..",
        "##..##.",
        "##...##",
        "##...##",
        "##...##",
        "##..##.",
        "#####..",
    ),
}

# Subtle top-to-bottom monochrome luminance gradient for each of the 7 rows
_ROW_SHADES: tuple[QColor, ...] = (
    QColor("#FFFFFF"),
    QColor("#F5F5F5"),
    QColor("#EAEAEA"),
    QColor("#DDDDDD"),
    QColor("#CECECE"),
    QColor("#BEBEBE"),
    QColor("#ADADAD"),
)


class PixelHoardLogo(QWidget):
    """Chunky 3D pixel-art HOARD mark with cascade intro, shimmer, and progress state."""

    WORD = "HOARD"
    PIXEL_SIZE = 5
    PIXEL_GAP = 1
    LETTER_GAP_COLS = 2
    EXTRUDE_MID = QColor("#454545")
    EXTRUDE_DEEP = QColor("#1B1B1B")
    DIM_FACE = QColor("#2C2C2C")
    HIGHLIGHT = QColor("#FFFFFF")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._grid = self._build_grid(self.WORD)
        self._rows = len(self._grid)
        self._cols = len(self._grid[0]) if self._rows else 0

        self._reveal_col = float(self._cols)
        self._shimmer_pos = -10.0
        self._pulse_alpha = 0.0
        self._download_progress: float | None = None

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(24)
        self._anim_timer.timeout.connect(self._tick)

        self._idle_glint_timer = QTimer(self)
        self._idle_glint_timer.setInterval(7000)
        self._idle_glint_timer.timeout.connect(self._start_shimmer)
        self._idle_glint_timer.start()

        step = self.PIXEL_SIZE + self.PIXEL_GAP
        width = self._cols * step - self.PIXEL_GAP + 4
        height = self._rows * step - self.PIXEL_GAP + 4
        self.setFixedSize(QSize(width, height))
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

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

    def play_intro(self) -> None:
        """Cascade-reveal pixels from left to right when entering the screen."""
        self._reveal_col = 0.0
        self._shimmer_pos = -6.0
        self._ensure_animating()

    def trigger_pulse(self) -> None:
        """Quick luminous pulse + shimmer sweep when user pastes a link."""
        self._pulse_alpha = 1.0
        self._start_shimmer()

    def set_download_progress(self, progress: float | None) -> None:
        """Bind download progress (0.0..1.0) directly onto the pixel wordmark."""
        if progress is None:
            self._download_progress = None
        else:
            self._download_progress = max(0.0, min(1.0, progress))
            self._ensure_animating()
        self.update()

    def _start_shimmer(self) -> None:
        if self._download_progress is not None:
            return
        self._shimmer_pos = -8.0
        self._ensure_animating()

    def _ensure_animating(self) -> None:
        if not self._anim_timer.isActive():
            self._anim_timer.start()

    def _tick(self) -> None:
        active = False

        if self._reveal_col < self._cols:
            self._reveal_col = min(float(self._cols), self._reveal_col + 2.4)
            active = True

        if -10.0 < self._shimmer_pos < self._cols + 14:
            self._shimmer_pos += 1.9
            active = True
        elif self._shimmer_pos >= self._cols + 14:
            self._shimmer_pos = -10.0

        if self._pulse_alpha > 0.0:
            self._pulse_alpha = max(0.0, self._pulse_alpha - 0.07)
            active = True

        if not active and self._download_progress is None:
            self._anim_timer.stop()

        self.update()

    def enterEvent(self, event: QEvent) -> None:
        self._start_shimmer()
        super().enterEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(Qt.PenStyle.NoPen)

        step = self.PIXEL_SIZE + self.PIXEL_GAP
        size = self.PIXEL_SIZE
        max_col = int(self._reveal_col)

        # Pass 1: Deep 3D extrusion (+4, +4)
        painter.setBrush(self.EXTRUDE_DEEP)
        for r, line in enumerate(self._grid):
            for c, cell in enumerate(line):
                if cell == "#" and c <= max_col:
                    painter.drawRect(QRectF(c * step + 4, r * step + 4, size, size))

        # Pass 2: Mid 3D extrusion (+2, +2)
        painter.setBrush(self.EXTRUDE_MID)
        for r, line in enumerate(self._grid):
            for c, cell in enumerate(line):
                if cell == "#" and c <= max_col:
                    painter.drawRect(QRectF(c * step + 2, r * step + 2, size, size))

        # Pass 3: Front face with vertical shade, shimmer sweep, and progress state
        progress_col = (
            self._download_progress * self._cols
            if self._download_progress is not None
            else None
        )
        for r, line in enumerate(self._grid):
            base_shade = _ROW_SHADES[r]
            for c, cell in enumerate(line):
                if cell != "#" or c > max_col:
                    continue

                if progress_col is not None:
                    color = self.HIGHLIGHT if c <= progress_col else self.DIM_FACE
                else:
                    diag = c + r * 0.7
                    dist = abs(diag - self._shimmer_pos)
                    if dist < 2.6 or self._pulse_alpha > 0.25:
                        color = self.HIGHLIGHT
                    else:
                        color = base_shade

                painter.setBrush(color)
                painter.drawRect(QRectF(c * step, r * step, size, size))
