"""Universal minimalist window control buttons (minimize, maximize/restore, close)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QWidget

from baixar.i18n import i18n, tr
from baixar.theme import theme_manager


class _WindowIconButton(QAbstractButton):
    """Minimalist monochrome window control button with clear universal glyph."""

    WIDTH = 30
    HEIGHT = 24
    RADIUS = 6.0

    def __init__(
        self,
        kind: str,
        tooltip: str,
        danger: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._kind = kind
        self._danger = danger
        self._hovered = False
        self._is_maximized = False

        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def sizeHint(self) -> QSize:
        return QSize(self.WIDTH, self.HEIGHT)

    def set_maximized_state(self, maximized: bool) -> None:
        if self._is_maximized != maximized:
            self._is_maximized = maximized
            self.setToolTip(tr("win.restore") if maximized else tr("win.maximize"))
            self.update()

    def enterEvent(self, event: QEvent) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        bg = self._background_color()
        if bg is not None:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)

        self._paint_glyph(painter, self._glyph_color())

    def _background_color(self) -> QColor | None:
        pal = theme_manager.current
        if self.isDown():
            return QColor("#A62216") if self._danger else QColor(pal.border_strong)
        if self._hovered:
            return QColor("#C42B1C") if self._danger else QColor(pal.surface_hover)
        return None

    def _glyph_color(self) -> QColor:
        pal = theme_manager.current
        if self._hovered or self.isDown():
            return QColor("#FFFFFF") if self._danger else QColor(pal.text)
        win = self.window()
        active = True if win is None else win.isActiveWindow()
        return QColor(pal.text_muted) if active else QColor(pal.text_subtle)

    def _paint_glyph(self, painter: QPainter, color: QColor) -> None:
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pen = QPen(color, 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if self._kind == "minimize":
            painter.drawLine(QPointF(cx - 4.5, cy), QPointF(cx + 4.5, cy))
        elif self._kind == "maximize":
            if self._is_maximized:
                # Overlapping restore squares
                painter.drawRoundedRect(QRectF(cx - 4.0, cy - 2.0, 6.0, 6.0), 1.0, 1.0)
                painter.drawLine(QPointF(cx - 2.0, cy - 4.0), QPointF(cx + 4.0, cy - 4.0))
                painter.drawLine(QPointF(cx + 4.0, cy - 4.0), QPointF(cx + 4.0, cy + 2.0))
            else:
                painter.drawRoundedRect(QRectF(cx - 4.2, cy - 4.2, 8.4, 8.4), 1.2, 1.2)
        elif self._kind == "close":
            painter.drawLine(QPointF(cx - 4.0, cy - 4.0), QPointF(cx + 4.0, cy + 4.0))
            painter.drawLine(QPointF(cx + 4.0, cy - 4.0), QPointF(cx - 4.0, cy + 4.0))


class WindowControls(QWidget):
    """Row of universal minimize, maximize/restore, and close buttons."""

    minimize_clicked = Signal()
    maximize_clicked = Signal()
    close_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self._min_btn = _WindowIconButton("minimize", tr("win.minimize"), parent=self)
        self._max_btn = _WindowIconButton("maximize", tr("win.maximize"), parent=self)
        self._close_btn = _WindowIconButton("close", tr("win.close"), danger=True, parent=self)

        self._min_btn.clicked.connect(self.minimize_clicked)
        self._max_btn.clicked.connect(self.maximize_clicked)
        self._close_btn.clicked.connect(self.close_clicked)

        layout.addWidget(self._min_btn)
        layout.addWidget(self._max_btn)
        layout.addWidget(self._close_btn)

        self._buttons = (self._min_btn, self._max_btn, self._close_btn)
        i18n.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._min_btn.setToolTip(tr("win.minimize"))
        self._max_btn.setToolTip(
            tr("win.restore") if self._max_btn._is_maximized else tr("win.maximize")
        )
        self._close_btn.setToolTip(tr("win.close"))

    def set_maximized(self, maximized: bool) -> None:
        self._max_btn.set_maximized_state(maximized)

    def refresh(self) -> None:
        for btn in self._buttons:
            btn.update()
