"""Cross-platform System Tray icon and menu using Qt6 QSystemTrayIcon."""

from __future__ import annotations

import sys

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget


def recommended_shortcut() -> str:
    """Return the conflict-free global shortcut label for the current OS."""
    return "Ctrl + Option + H" if sys.platform == "darwin" else "Ctrl + Alt + H"


def _build_tray_icon() -> QIcon:
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#111111"))
    painter.drawRoundedRect(QRectF(2.0, 2.0, 28.0, 28.0), 7.0, 7.0)

    pen = QPen(
        QColor("#F5F5F5"),
        2.3,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    painter.drawLine(QPointF(16.0, 7.5), QPointF(16.0, 18.5))
    painter.drawLine(QPointF(11.5, 14.5), QPointF(16.0, 19.0))
    painter.drawLine(QPointF(20.5, 14.5), QPointF(16.0, 19.0))

    painter.drawLine(QPointF(8.5, 20.0), QPointF(8.5, 23.5))
    painter.drawLine(QPointF(8.5, 23.5), QPointF(23.5, 23.5))
    painter.drawLine(QPointF(23.5, 23.5), QPointF(23.5, 20.0))

    painter.end()
    return QIcon(pm)


class HoardTrayIcon(QSystemTrayIcon):
    """System tray controller for quick show/hide and clean exit."""

    toggle_requested = Signal()
    quit_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(_build_tray_icon(), parent)
        self.setToolTip(f"Hoard  ({recommended_shortcut()})")

        menu = QMenu()
        toggle_action = QAction("Mostrar / Ocultar Hoard", menu)
        toggle_action.triggered.connect(self.toggle_requested.emit)
        menu.addAction(toggle_action)

        shortcut_action = QAction(f"Atalho: {recommended_shortcut()}", menu)
        shortcut_action.setEnabled(False)
        menu.addAction(shortcut_action)

        menu.addSeparator()

        quit_action = QAction("Sair", menu)
        quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_action)

        self._menu = menu
        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.toggle_requested.emit()
