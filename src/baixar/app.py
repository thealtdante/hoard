"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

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
    setup_view = SetupView(parent=window.body)
    window.content_layout.addWidget(setup_view)

    _center_on_screen(window)
    window.show()
    QTimer.singleShot(0, setup_view.start_check)

    return app.exec()
