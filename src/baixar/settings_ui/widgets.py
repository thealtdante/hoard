"""Minimal vector icon buttons and toggle switch for Hoard settings."""

from __future__ import annotations

import math

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget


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
        if self.isDown():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#242424"))
            painter.drawRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
            return QColor("#FFFFFF")
        if self._hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#181818"))
            painter.drawRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
            return QColor("#F2F2F2")
        return QColor("#7A7A7A")


class GearIconButton(_IconButtonBase):
    """Minimalist vector gear icon button (no text label)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Configurações", parent)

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
        super().__init__("Escolher pasta", parent)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = self._paint_bg(painter)

        # Subtle outline box so the folder button reads clearly next to the path
        if not self._hovered and not self.isDown():
            painter.setPen(QPen(QColor("#242424"), 1.0))
            painter.setBrush(QColor("#111111"))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 7.0, 7.0)
            color = QColor("#B0B0B0")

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
        super().__init__("Fechar", parent)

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

    def sizeHint(self) -> QSize:
        return QSize(self.WIDTH, self.HEIGHT)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        checked = self.isChecked()
        track_color = QColor("#F2F2F2") if checked else QColor("#1E1E1E")
        knob_color = QColor("#000000") if checked else QColor("#787878")

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(QRectF(0, 0, self.WIDTH, self.HEIGHT), self.HEIGHT / 2.0, self.HEIGHT / 2.0)

        knob_d = self.HEIGHT - 6
        knob_x = (self.WIDTH - knob_d - 3) if checked else 3
        painter.setBrush(knob_color)
        painter.drawEllipse(QRectF(knob_x, 3, knob_d, knob_d))
