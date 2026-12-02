"""Cross-platform System Tray icon and menu using Qt6 QSystemTrayIcon."""

from __future__ import annotations

import sys

from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from baixar.assets import icon_path
from baixar.i18n import i18n, tr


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
        self.setToolTip(tr("tray.tooltip", shortcut=recommended_shortcut()))

        menu = QMenu()
        self._toggle_action = QAction(tr("tray.toggle"), menu)
        self._toggle_action.triggered.connect(self.toggle_requested.emit)
        menu.addAction(self._toggle_action)

        self._shortcut_action = QAction(tr("tray.shortcut", shortcut=recommended_shortcut()), menu)
        self._shortcut_action.setEnabled(False)
        menu.addAction(self._shortcut_action)

        menu.addSeparator()

        self._quit_action = QAction(tr("tray.quit"), menu)
        self._quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(self._quit_action)

        self._menu = menu
        self.setContextMenu(menu)
        self.activated.connect(self._on_activated)
        i18n.language_changed.connect(self.retranslate_ui)

    def retranslate_ui(self, _lang: str = "") -> None:
        self.setToolTip(tr("tray.tooltip", shortcut=recommended_shortcut()))
        self._toggle_action.setText(tr("tray.toggle"))
        self._shortcut_action.setText(tr("tray.shortcut", shortcut=recommended_shortcut()))
        self._quit_action.setText(tr("tray.quit"))

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.toggle_requested.emit()
