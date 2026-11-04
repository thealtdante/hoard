"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QStackedWidget

from baixar.home_ui import AdvancedModal, AdvancedOptions, HomeView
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
    advanced_options = AdvancedOptions()
    home_view = HomeView(advanced_options=advanced_options, parent=stack)
    stack.addWidget(setup_view)
    stack.addWidget(home_view)

    settings_modal = SettingsModal(host=window.body)
    home_view.settings_requested.connect(settings_modal.open_modal)

    advanced_modal = AdvancedModal(host=window.body, options=advanced_options)
    home_view.advanced_requested.connect(advanced_modal.open_modal)
    advanced_modal.options_changed.connect(lambda _opts: home_view.sync_advanced_pills())

    def _open_home(_results: dict) -> None:
        stack.setCurrentWidget(home_view)
        home_view.focus_input()

    setup_view.setup_completed.connect(_open_home)

    _center_on_screen(window)
    window.show()
    QTimer.singleShot(0, setup_view.start_check)

    return app.exec()
