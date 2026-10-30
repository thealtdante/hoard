"""Cross-platform frameless rounded window for Linux, macOS, and Windows."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRectF, Qt
from PySide6.QtGui import (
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


class FramelessWindow(QWidget):
    """OS-agnostic borderless window with anti-aliased rounded corners.

    Uses Qt6's native `startSystemMove` and `startSystemResize` APIs so window
    dragging and resizing work uniformly across Linux (Wayland/X11), macOS,
    and Windows without platform-specific native hacks.
    """

    CORNER_RADIUS = 14.0
    RESIZE_MARGIN = 6
    BACKGROUND_COLOR = QColor("#000000")
    BORDER_COLOR = QColor("#1E1E1E")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._drag_offset: QPoint | None = None

        self.setWindowFlags(
            Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.setMinimumSize(480, 360)
        self.resize(920, 680)

        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(1, 1, 1, 1)
        self.content_layout.setSpacing(0)

        self._bind_shortcuts()

    def _bind_shortcuts(self) -> None:
        for key in (QKeySequence.StandardKey.Quit, QKeySequence.StandardKey.Close):
            shortcut = QShortcut(key, self)
            shortcut.activated.connect(self.close)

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

        painter.fillPath(path, self.BACKGROUND_COLOR)

        if not self._is_full_bleed():
            painter.setPen(QPen(self.BORDER_COLOR, 1.0))
            painter.drawPath(path)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        local_pos = event.position().toPoint()
        edges = self._edges_at(local_pos)
        handle = self.windowHandle()

        if edges and handle is not None:
            handle.startSystemResize(edges)
            event.accept()
            return

        if handle is not None and handle.startSystemMove():
            event.accept()
            return

        self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return

        edges = self._edges_at(event.position().toPoint())
        self.setCursor(self._cursor_for_edges(edges))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self.isMaximized():
                self.showNormal()
            else:
                self.showMaximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.WindowStateChange:
            self.update()
        super().changeEvent(event)
