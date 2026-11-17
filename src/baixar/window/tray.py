"""Cross-platform System Tray icon and menu using Qt6 QSystemTrayIcon."""

from __future__ import annotations

import sys

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from baixar.assets import icon_path


def recommended_shortcut() -> str:
    """Return the conflict-free global shortcut label for the current OS."""
    return "Ctrl + Option + H" if sys.platform == "darwin" else "Ctrl + Alt + H"


def _build_tray_icon() -> QIcon:
    path = icon_path("app-icon-3d.png")
    return QIcon(str(path)) if path.is_file() else QIcon()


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
