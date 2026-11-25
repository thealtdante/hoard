"""OS-agnostic dual-handle horizontal range slider and timestamp formatter."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget

from baixar.theme import theme_manager


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    total = max(0, int(round(seconds)))
    hh, rem = divmod(total, 3600)
    mm, ss = divmod(rem, 60)
    if hh > 0:
        return f"{hh:02d}:{mm:02d}:{ss:02d}"
    return f"{mm:02d}:{ss:02d}"


class RangeSlider(QWidget):
    """OS-agnostic dual-handle horizontal range slider painted with QPainter."""

    range_changed = Signal(int, int)

    HANDLE_RADIUS = 7.0
    PAD_X = 9.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._max_sec = 600
        self._start_sec = 0
        self._end_sec = 600
        self._active_handle: str | None = None
        self._hovered_handle: str | None = None

        self.setFixedHeight(26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        theme_manager.theme_changed.connect(self.update)

    @property
    def max_seconds(self) -> int:
        return self._max_sec

    def set_bounds(self, max_sec: int, start_sec: int, end_sec: int) -> None:
        self._max_sec = max(10, max_sec)
        self._start_sec = max(0, min(self._max_sec - 1, start_sec))
        self._end_sec = max(self._start_sec + 1, min(self._max_sec, end_sec))
        self.update()

    def _track_span(self) -> tuple[float, float]:
        left = self.PAD_X
        right = max(left + 10.0, self.width() - self.PAD_X)
        return left, right

    def _x_for_sec(self, sec: int) -> float:
        left, right = self._track_span()
        ratio = sec / max(1, self._max_sec)
        return left + ratio * (right - left)

    def _sec_for_x(self, x: float) -> int:
        left, right = self._track_span()
        ratio = max(0.0, min(1.0, (x - left) / max(1.0, right - left)))
        return int(round(ratio * self._max_sec))

    def _pick_handle(self, x: float) -> str:
        sx = self._x_for_sec(self._start_sec)
        ex = self._x_for_sec(self._end_sec)
        if abs(x - sx) <= abs(x - ex):
            return "start"
        return "end"

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        x = event.position().x()
        self._active_handle = self._pick_handle(x)
        self._apply_drag(x)
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        x = event.position().x()
        if self._active_handle is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self._apply_drag(x)
            event.accept()
            return
        sx = self._x_for_sec(self._start_sec)
        ex = self._x_for_sec(self._end_sec)
        near_s = abs(x - sx) <= 12.0
        near_e = abs(x - ex) <= 12.0
        hovered = ("start" if abs(x - sx) <= abs(x - ex) else "end") if (near_s or near_e) else None
        if hovered != self._hovered_handle:
            self._hovered_handle = hovered
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._active_handle = None
        super().mouseReleaseEvent(event)

    def _apply_drag(self, x: float) -> None:
        sec = self._sec_for_x(x)
        if self._active_handle == "start":
            new_start = max(0, min(self._end_sec - 1, sec))
            if new_start != self._start_sec:
                self._start_sec = new_start
                self.update()
                self.range_changed.emit(self._start_sec, self._end_sec)
        elif self._active_handle == "end":
            new_end = min(self._max_sec, max(self._start_sec + 1, sec))
            if new_end != self._end_sec:
                self._end_sec = new_end
                self.update()
                self.range_changed.emit(self._start_sec, self._end_sec)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pal = theme_manager.current

        left, right = self._track_span()
        cy = self.height() / 2.0
        sx = self._x_for_sec(self._start_sec)
        ex = self._x_for_sec(self._end_sec)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(pal.border))
        painter.drawRoundedRect(QRectF(left, cy - 2.0, right - left, 4.0), 2.0, 2.0)

        painter.setBrush(QColor(pal.accent))
        painter.drawRoundedRect(QRectF(sx, cy - 2.0, max(2.0, ex - sx), 4.0), 2.0, 2.0)

        for name, hx in (("start", sx), ("end", ex)):
            is_hot = self._active_handle == name or self._hovered_handle == name
            r = self.HANDLE_RADIUS + (1.0 if is_hot else 0.0)
            painter.setBrush(QColor(pal.accent_hover if is_hot else pal.accent))
            painter.setPen(QPen(QColor(pal.bg), 2.0))
            painter.drawEllipse(QPointF(hx, cy), r, r)
