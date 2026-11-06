"""Custom slim frameless window header with logo, centered title, and controls."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QWidget

from baixar.theme import ThemePalette, theme_manager
from baixar.window.controls import WindowControls


class _AppLogoIcon(QWidget):
    """Minimal monochrome vector logo mark for Hoard (archive tray + arrow)."""

    SIZE = 16

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        pen = QPen(
            QColor(theme_manager.current.text),
            1.5,
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Downward arrow shaft + chevron
        painter.drawLine(QPointF(8.0, 2.2), QPointF(8.0, 9.8))
        painter.drawLine(QPointF(5.2, 7.2), QPointF(8.0, 10.0))
        painter.drawLine(QPointF(10.8, 7.2), QPointF(8.0, 10.0))

        # Minimal open vault/tray base
        painter.drawLine(QPointF(2.8, 10.5), QPointF(2.8, 13.2))
        painter.drawLine(QPointF(2.8, 13.2), QPointF(13.2, 13.2))
        painter.drawLine(QPointF(13.2, 13.2), QPointF(13.2, 10.5))


class WindowHeader(QWidget):
    """Slim dark header bar with logo on left, centered title, and controls."""

    HEIGHT = 34
    BORDER_COLOR = QColor("#181818")

    def __init__(
        self,
        title: str = "Hoard",
        resize_margin: int = 6,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._resize_margin = resize_margin
        self._drag_offset: QPoint | None = None

        self.setFixedHeight(self.HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

        grid = QGridLayout(self)
        grid.setContentsMargins(12, 0, 8, 0)
        grid.setSpacing(0)

        left_container = QWidget(self)
        left_container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.left_layout = QHBoxLayout(left_container)
        self.left_layout.setContentsMargins(0, 0, 0, 0)
        self.left_layout.setSpacing(8)
        self._logo = _AppLogoIcon(left_container)
        self.left_layout.addWidget(self._logo)

        self._title_label = QLabel(title, self)
        self._title_label.setStyleSheet(
            "color: #E8E8E8; font-size: 12px; font-weight: 600;"
            " letter-spacing: 0.4px; background: transparent;"
        )
        self._title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        right_container = QWidget(self)
        right_container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.right_layout = QHBoxLayout(right_container)
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.setSpacing(6)

        self._controls = WindowControls(right_container)
        self._controls.minimize_clicked.connect(self._on_minimize)
        self._controls.maximize_clicked.connect(self._on_toggle_maximize)
        self._controls.close_clicked.connect(self._on_close)
        self.right_layout.addWidget(self._controls, 0, Qt.AlignmentFlag.AlignVCenter)

        # Span all 3 columns for true mathematical horizontal centering.
        grid.addWidget(self._title_label, 0, 0, 1, 3, Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(left_container, 0, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(right_container, 0, 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        grid.setColumnStretch(1, 1)

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    def apply_theme(self, palette: ThemePalette) -> None:
        self._title_label.setStyleSheet(
            f"color: {palette.text}; font-size: 12px; font-weight: 600;"
            " letter-spacing: 0.4px; background: transparent;"
        )
        self._logo.update()
        self._controls.refresh()
        self.update()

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
        painter.setPen(QPen(QColor(theme_manager.current.divider), 1.0))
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
