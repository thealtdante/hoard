"""Cross-platform frameless rounded window for Linux, macOS, and Windows."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRectF, Qt, Signal
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QShortcut,
)
from PySide6.QtWidgets import QVBoxLayout, QWidget

from baixar.theme import ThemePalette, theme_manager
from baixar.window.header import WindowHeader


class FramelessWindow(QWidget):
    """OS-agnostic borderless window with anti-aliased rounded corners.

    Uses Qt6's native `startSystemMove` and `startSystemResize` APIs so window
    dragging and resizing work uniformly across Linux (Wayland/X11), macOS,
    and Windows without platform-specific native hacks.
    """

    CORNER_RADIUS = 14.0
    RESIZE_MARGIN = 6
    quit_requested = Signal()

    def __init__(self, title: str = "Hoard", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._drag_offset: QPoint | None = None
        self._hide_to_tray = False
        self._bg_color = QColor(theme_manager.current.bg)
        self._border_color = QColor(theme_manager.current.window_border)

        self.setWindowTitle(title)
        self.setWindowFlags(
            Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.setMinimumSize(520, 540)
        self.resize(740, 690)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(1, 1, 1, 1)
        root_layout.setSpacing(0)

        self.header = WindowHeader(
            title=title,
            resize_margin=self.RESIZE_MARGIN,
            parent=self,
        )
        root_layout.addWidget(self.header)

        self.body = QWidget(self)
        self.body.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.body.setMouseTracking(True)
        self.body.setCursor(Qt.CursorShape.ArrowCursor)
        self.content_layout = QVBoxLayout(self.body)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)
        root_layout.addWidget(self.body, 1)

        self._bind_shortcuts()
        theme_manager.theme_changed.connect(self.apply_theme)

    def apply_theme(self, palette: ThemePalette) -> None:
        self._bg_color = QColor(palette.bg)
        self._border_color = QColor(palette.window_border)
        self.update()

    def _bind_shortcuts(self) -> None:
        quit_sc = QShortcut(QKeySequence.StandardKey.Quit, self)
        quit_sc.activated.connect(self.quit_requested.emit)
        close_sc = QShortcut(QKeySequence.StandardKey.Close, self)
        close_sc.activated.connect(self.close)

    def set_hide_to_tray(self, enabled: bool) -> None:
        self._hide_to_tray = enabled

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._hide_to_tray:
            event.ignore()
            self.hide()
            return
        super().closeEvent(event)

    def _is_full_bleed(self) -> bool:
        return self.isMaximized() or self.isFullScreen()

    def _edges_at(self, pos: QPoint) -> Qt.Edge:
        if self._is_full_bleed():
            return Qt.Edge(0)

        margin = self.RESIZE_MARGIN
        edges = Qt.Edge(0)
        if pos.x() <= margin:
            edges |= Qt.Edge.LeftEdge
        elif pos.x() >= self.width() - margin:
            edges |= Qt.Edge.RightEdge

        if pos.y() <= margin:
            edges |= Qt.Edge.TopEdge
        elif pos.y() >= self.height() - margin:
            edges |= Qt.Edge.BottomEdge

        return edges

    def _cursor_for_edges(self, edges: Qt.Edge) -> Qt.CursorShape:
        left = bool(edges & Qt.Edge.LeftEdge)
        right = bool(edges & Qt.Edge.RightEdge)
        top = bool(edges & Qt.Edge.TopEdge)
        bottom = bool(edges & Qt.Edge.BottomEdge)

        if (left and top) or (right and bottom):
            return Qt.CursorShape.SizeFDiagCursor
        if (right and top) or (left and bottom):
            return Qt.CursorShape.SizeBDiagCursor
        if left or right:
            return Qt.CursorShape.SizeHorCursor
        if top or bottom:
            return Qt.CursorShape.SizeVerCursor
        return Qt.CursorShape.ArrowCursor

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        radius = 0.0 if self._is_full_bleed() else self.CORNER_RADIUS
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        painter.fillPath(path, self._bg_color)

        if not self._is_full_bleed():
            painter.setPen(QPen(self._border_color, 1.0))
            painter.drawPath(path)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        edges = self._edges_at(event.position().toPoint())
        handle = self.windowHandle()
        if edges and handle is not None:
            handle.startSystemResize(edges)
            event.accept()
            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        edges = self._edges_at(event.position().toPoint())
        self.setCursor(self._cursor_for_edges(edges))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() in (
            QEvent.Type.WindowStateChange,
            QEvent.Type.ActivationChange,
        ):
            self.header.sync_window_state()
            self.update()
        super().changeEvent(event)
