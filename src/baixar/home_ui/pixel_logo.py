"""Bold 3D-extruded pixel-art HOARD wordmark with shimmer and reactive states."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

from baixar.theme import ThemePalette, theme_manager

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

def _lerp_shades(top_hex: str, bottom_hex: str, rows: int = 7) -> tuple[QColor, ...]:
    c1 = QColor(top_hex)
    c2 = QColor(bottom_hex)
    out: list[QColor] = []
    for i in range(rows):
        t = i / max(1, rows - 1)
        out.append(
            QColor(
                int(c1.red() + (c2.red() - c1.red()) * t),
                int(c1.green() + (c2.green() - c1.green()) * t),
                int(c1.blue() + (c2.blue() - c1.blue()) * t),
            )
        )
    return tuple(out)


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
        self._row_shades = _lerp_shades(theme_manager.current.logo_top, theme_manager.current.logo_bottom)
        self._extrude_mid = QColor(theme_manager.current.logo_mid_3d)
        self._extrude_deep = QColor(theme_manager.current.logo_deep_3d)
        self._dim_face = QColor(theme_manager.current.logo_dim)
        self._highlight = QColor("#6B6B6B" if theme_manager.current.is_light else theme_manager.current.logo_top)
        self._progress_fill = QColor(theme_manager.current.logo_top)
        theme_manager.theme_changed.connect(self.apply_theme)

    def apply_theme(self, pal: ThemePalette) -> None:
        self._row_shades = _lerp_shades(pal.logo_top, pal.logo_bottom)
        self._extrude_mid = QColor(pal.logo_mid_3d)
        self._extrude_deep = QColor(pal.logo_deep_3d)
        self._dim_face = QColor(pal.logo_dim)
        self._progress_fill = QColor(pal.accent if pal.is_3d else pal.logo_top)
        self._highlight = QColor("#6B6B6B" if pal.is_light else (pal.accent if pal.is_3d else pal.logo_top))
        self.update()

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
        painter.setBrush(self._extrude_deep)
        for r, line in enumerate(self._grid):
            for c, cell in enumerate(line):
                if cell == "#" and c <= max_col:
                    painter.drawRect(QRectF(c * step + 4, r * step + 4, size, size))

        # Pass 2: Mid 3D extrusion (+2, +2)
        painter.setBrush(self._extrude_mid)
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
            base_shade = self._row_shades[r]
            for c, cell in enumerate(line):
                if cell != "#" or c > max_col:
                    continue

                if progress_col is not None:
                    color = self._progress_fill if c <= progress_col else self._dim_face
                else:
                    diag = c + r * 0.7
                    dist = abs(diag - self._shimmer_pos)
                    if dist < 2.6 or self._pulse_alpha > 0.25:
                        color = self._highlight
                    else:
                        color = base_shade

                painter.setBrush(color)
                painter.drawRect(QRectF(c * step, r * step, size, size))
