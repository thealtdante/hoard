"""Custom frameless window header with cross-platform window controls."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QWidget,
)


class _WindowDotButton(QAbstractButton):
    """Circular window control button with anti-aliased glyph on group hover."""

    DIAMETER = 13
    HIT_SIZE = 20

    def __init__(
        self,
        kind: str,
        color: str,
        tooltip: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._kind = kind
        self._color = QColor(color)
        self._inactive_color = QColor("#3A3A3A")
        self._glyph_color = QColor("#1A1A1A")
        self._show_glyph = False
        self._is_maximized = False

        self.setFixedSize(self.HIT_SIZE, self.HIT_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def sizeHint(self) -> QSize:
        return QSize(self.HIT_SIZE, self.HIT_SIZE)

    def set_glyph_visible(self, visible: bool) -> None:
        if self._show_glyph != visible:
            self._show_glyph = visible
            self.update()

    def set_maximized_state(self, maximized: bool) -> None:
        if self._is_maximized != maximized:
            self._is_maximized = maximized
            self.setToolTip("Restaurar" if maximized else "Maximizar")
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        win = self.window()
        active = True if win is None else win.isActiveWindow()
        base = self._color if (active or self._show_glyph) else self._inactive_color
        if self.isDown():
            base = base.darker(120)

        offset = (self.HIT_SIZE - self.DIAMETER) / 2.0
        circle = QRectF(offset, offset, self.DIAMETER, self.DIAMETER)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(base)
        painter.drawEllipse(circle)

        if self._show_glyph:
            self._paint_glyph(painter, circle)

    def _paint_glyph(self, painter: QPainter, rect: QRectF) -> None:
        cx = rect.center().x()
        cy = rect.center().y()
        pen = QPen(self._glyph_color, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if self._kind == "minimize":
            painter.drawLine(QPointF(cx - 3.0, cy), QPointF(cx + 3.0, cy))
        elif self._kind == "maximize":
            if self._is_maximized:
                painter.drawRect(QRectF(cx - 2.6, cy - 2.6, 5.2, 5.2))
            else:
                painter.drawLine(QPointF(cx - 2.8, cy), QPointF(cx + 2.8, cy))
                painter.drawLine(QPointF(cx, cy - 2.8), QPointF(cx, cy + 2.8))
        elif self._kind == "close":
            painter.drawLine(QPointF(cx - 2.5, cy - 2.5), QPointF(cx + 2.5, cy + 2.5))
            painter.drawLine(QPointF(cx + 2.5, cy - 2.5), QPointF(cx - 2.5, cy + 2.5))


class _WindowControlsGroup(QWidget):
    """Container that reveals glyphs on all three buttons when hovered."""

    minimize_clicked = Signal()
    maximize_clicked = Signal()
    close_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._min_btn = _WindowDotButton("minimize", "#F5A623", "Minimizar", self)
        self._max_btn = _WindowDotButton("maximize", "#28C840", "Maximizar", self)
        self._close_btn = _WindowDotButton("close", "#FF5F56", "Fechar", self)

        self._min_btn.clicked.connect(self.minimize_clicked)
        self._max_btn.clicked.connect(self.maximize_clicked)
        self._close_btn.clicked.connect(self.close_clicked)

        layout.addWidget(self._min_btn)
        layout.addWidget(self._max_btn)
        layout.addWidget(self._close_btn)

        self._buttons = (self._min_btn, self._max_btn, self._close_btn)

    def set_maximized(self, maximized: bool) -> None:
        self._max_btn.set_maximized_state(maximized)

    def refresh(self) -> None:
        for btn in self._buttons:
            btn.update()

    def enterEvent(self, event: QEvent) -> None:
        for btn in self._buttons:
            btn.set_glyph_visible(True)
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        for btn in self._buttons:
            btn.set_glyph_visible(False)
        super().leaveEvent(event)


class WindowHeader(QWidget):
    """Minimal dark header bar with drag, double-click maximize, and controls."""

    HEIGHT = 46
    BORDER_COLOR = QColor("#181818")

    def __init__(
        self,
        title: str = "Baixar",
        resize_margin: int = 6,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._resize_margin = resize_margin
        self._drag_offset: QPoint | None = None

        self.setFixedHeight(self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 14, 0)
        layout.setSpacing(10)

        self.left_layout = QHBoxLayout()
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        self.left_layout.setSpacing(8)

        self._brand_label = QLabel(title, self)
        self._brand_label.setStyleSheet(
            "color: #F2F2F2; font-size: 13px; font-weight: 600; background: transparent;"
        )
        self._brand_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.left_layout.addWidget(self._brand_label)

        self.center_layout = QHBoxLayout()
        self.center_layout.setContentsMargins(0, 0, 0, 0)
        self.center_layout.setSpacing(6)

        self.right_layout = QHBoxLayout()
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.setSpacing(8)

        self._controls = _WindowControlsGroup(self)
        self._controls.minimize_clicked.connect(self._on_minimize)
        self._controls.maximize_clicked.connect(self._on_toggle_maximize)
        self._controls.close_clicked.connect(self._on_close)

        layout.addLayout(self.left_layout)
        layout.addStretch(1)
        layout.addLayout(self.center_layout)
        layout.addStretch(1)
        layout.addLayout(self.right_layout)
        layout.addWidget(self._controls, 0, Qt.AlignmentFlag.AlignVCenter)

    def sync_window_state(self) -> None:
        win = self.window()
        if win is not None:
            self._controls.set_maximized(win.isMaximized())
        self._controls.refresh()

    def _on_minimize(self) -> None:
        win = self.window()
        if win is not None:
            win.showMinimized()

    def _on_toggle_maximize(self) -> None:
        win = self.window()
        if win is None:
            return
        if win.isMaximized():
            win.showNormal()
        else:
            win.showMaximized()

    def _on_close(self) -> None:
        win = self.window()
        if win is not None:
            win.close()

    def _in_resize_zone(self, pos: QPoint) -> bool:
        win = self.window()
        if win is not None and (win.isMaximized() or win.isFullScreen()):
            return False
        m = self._resize_margin
        return pos.y() <= m or pos.x() <= m or pos.x() >= self.width() - m

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setPen(QPen(self.BORDER_COLOR, 1.0))
        y = self.height() - 1
        painter.drawLine(0, y, self.width(), y)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        if self._in_resize_zone(event.position().toPoint()):
            event.ignore()
            return

        win = self.window()
        if win is None:
            return

        handle = win.windowHandle()
        if handle is not None and handle.startSystemMove():
            event.accept()
            return

        self._drag_offset = event.globalPosition().toPoint() - win.frameGeometry().topLeft()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            win = self.window()
            if win is not None:
                win.move(event.globalPosition().toPoint() - self._drag_offset)
                event.accept()
                return

        if self._in_resize_zone(event.position().toPoint()):
            event.ignore()
            return

        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._in_resize_zone(event.position().toPoint()):
                event.ignore()
                return
            self._on_toggle_maximize()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
