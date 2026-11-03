"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QStackedWidget

from baixar.home_ui import HomeView
from baixar.settings_ui import SettingsModal
from baixar.setup_ui import SetupView
from baixar.window import FramelessWindow


def _center_on_screen(window: FramelessWindow) -> None:
    screen = window.screen() or QApplication.primaryScreen()
    if screen is None:
        return
    geometry = screen.availableGeometry()
    frame = window.frameGeometry()
    frame.moveCenter(geometry.center())
    window.move(frame.topLeft())


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Hoard")
    app.setOrganizationName("Hoard")

    window = FramelessWindow(title="Hoard")
    stack = QStackedWidget(window.body)
    window.content_layout.addWidget(stack)

    setup_view = SetupView(parent=stack)
    home_view = HomeView(parent=stack)
    stack.addWidget(setup_view)
    stack.addWidget(home_view)

    settings_modal = SettingsModal(host=window.body)
    home_view.settings_requested.connect(settings_modal.open_modal)

    def _open_home(_results: dict) -> None:
        stack.setCurrentWidget(home_view)
        home_view.focus_input()

    setup_view.setup_completed.connect(_open_home)

    _center_on_screen(window)
    window.show()
    QTimer.singleShot(0, setup_view.start_check)

    return app.exec()
