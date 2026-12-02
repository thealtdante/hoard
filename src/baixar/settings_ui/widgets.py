"""Minimal vector icon buttons and toggle switch for Hoard settings."""

from __future__ import annotations

import math

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen, QWheelEvent
from PySide6.QtWidgets import QAbstractButton, QComboBox, QLabel, QSizePolicy, QWidget

from baixar.i18n import i18n, tr
from baixar.theme import theme_manager


class ElidedLabel(QLabel):
    """Single-line QLabel that elides text with '...' when space is tight."""

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().color(self.foregroundRole()))
        elided = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, max(0, self.width())
        )
        painter.drawText(self.rect(), int(self.alignment()), elided)


class _IconButtonBase(QAbstractButton):
    """Base square hoverable monochrome vector icon button."""

    SIZE = 28
    RADIUS = 7.0

    def __init__(self, tooltip: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._hovered = False
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip(tooltip)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        theme_manager.theme_changed.connect(self.update)

    def sizeHint(self) -> QSize:
        return QSize(self.SIZE, self.SIZE)

    def enterEvent(self, event: QEvent) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def _paint_bg(self, painter: QPainter) -> QColor:
        pal = theme_manager.current
        if self.isDown():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(pal.border_strong))
            painter.drawRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
            return QColor(pal.text)
        if self._hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(pal.surface_hover))
            painter.drawRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
            return QColor(pal.text)
        return QColor(pal.text_muted)


class GearIconButton(_IconButtonBase):
    """Minimalist vector gear icon button (no text label)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(tr("home.settings_tip"), parent)
        i18n.language_changed.connect(lambda _l="": self.setToolTip(tr("home.settings_tip")))

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = self._paint_bg(painter)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pen = QPen(color, 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # Center ring and outer hub
        painter.drawEllipse(QPointF(cx, cy), 2.3, 2.3)
        painter.drawEllipse(QPointF(cx, cy), 5.2, 5.2)

        # 8 crisp radial teeth
        for i in range(8):
            angle = math.radians(i * 45)
            cos_a, sin_a = math.cos(angle), math.sin(angle)
            p1 = QPointF(cx + cos_a * 5.3, cy + sin_a * 5.3)
            p2 = QPointF(cx + cos_a * 7.1, cy + sin_a * 7.1)
            painter.drawLine(p1, p2)


class FolderIconButton(_IconButtonBase):
    """Minimalist vector folder icon button for picking a directory."""

    SIZE = 32

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(tr("gen.pick_dest"), parent)
        i18n.language_changed.connect(lambda _l="": self.setToolTip(tr("gen.pick_dest")))

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = self._paint_bg(painter)

        # Subtle outline box so the folder button reads clearly next to the path
        if not self._hovered and not self.isDown():
            pal = theme_manager.current
            painter.setPen(QPen(QColor(pal.border), 1.0))
            painter.setBrush(QColor(pal.surface_alt))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 7.0, 7.0)
            color = QColor(pal.text_muted)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pen = QPen(color, 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        path = QPainterPath()
        path.moveTo(cx - 6.5, cy - 4.5)
        path.lineTo(cx - 2.0, cy - 4.5)
        path.lineTo(cx - 0.5, cy - 2.6)
        path.lineTo(cx + 6.5, cy - 2.6)
        path.lineTo(cx + 6.5, cy + 5.0)
        path.lineTo(cx - 6.5, cy + 5.0)
        path.closeSubpath()
        painter.drawPath(path)


class CloseIconButton(_IconButtonBase):
    """Minimalist close (×) button for in-window modal header."""

    SIZE = 26

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(tr("win.close"), parent)
        i18n.language_changed.connect(lambda _l="": self.setToolTip(tr("win.close")))

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = self._paint_bg(painter)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pen = QPen(color, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(cx - 3.6, cy - 3.6), QPointF(cx + 3.6, cy + 3.6))
        painter.drawLine(QPointF(cx + 3.6, cy - 3.6), QPointF(cx - 3.6, cy + 3.6))


class ToggleSwitch(QAbstractButton):
    """Crisp monochrome pill toggle switch."""

    WIDTH = 38
    HEIGHT = 22

    def __init__(self, checked: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        theme_manager.theme_changed.connect(self.update)

    def sizeHint(self) -> QSize:
        return QSize(self.WIDTH, self.HEIGHT)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        pal = theme_manager.current
        checked = self.isChecked()
        track_color = QColor(pal.accent) if checked else QColor(pal.border)
        knob_color = QColor(pal.accent_text) if checked else QColor(pal.text_muted)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(QRectF(0, 0, self.WIDTH, self.HEIGHT), self.HEIGHT / 2.0, self.HEIGHT / 2.0)

        knob_d = self.HEIGHT - 6
        knob_x = (self.WIDTH - knob_d - 3) if checked else 3
        painter.setBrush(knob_color)
        painter.drawEllipse(QRectF(knob_x, 3, knob_d, knob_d))


class SelectBox(QComboBox):
    """QComboBox with a crisp vector chevron and wheel-scroll protection."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.setMinimumContentsLength(4)

    def wheelEvent(self, event: QWheelEvent) -> None:
        # Ignore wheel events so scrolling a settings page never changes values accidentally
        event.ignore()

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = QColor(theme_manager.current.text_muted if self.isEnabled() else theme_manager.current.text_subtle)
        pen = QPen(color, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        cx = float(self.width()) - 14.0
        cy = float(self.height()) / 2.0
        painter.drawLine(QPointF(cx - 3.5, cy - 1.5), QPointF(cx, cy + 2.0))
        painter.drawLine(QPointF(cx, cy + 2.0), QPointF(cx + 3.5, cy - 1.5))
