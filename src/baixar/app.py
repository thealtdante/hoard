"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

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
    _center_on_screen(window)
    window.show()

    return app.exec()
