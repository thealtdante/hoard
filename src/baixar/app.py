"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QStackedWidget

from baixar.config import load_config, save_config
from baixar.deps import DepResult, DepStatus, QuickCheckWorker
from baixar.home_ui import AdvancedModal, AdvancedOptions, HomeView
from baixar.settings_ui import SettingsModal
from baixar.setup_ui import SetupView, SplashView
from baixar.theme import ThemePalette, theme_manager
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

    cfg = load_config()
    theme_manager.set_theme(cfg.theme)

    window = FramelessWindow(title="Hoard")
    stack = QStackedWidget(window.body)
    window.content_layout.addWidget(stack)

    splash_view = SplashView(parent=stack)
    setup_view = SetupView(parent=stack)
    advanced_options = AdvancedOptions()
    home_view = HomeView(advanced_options=advanced_options, parent=stack)

    stack.addWidget(splash_view)
    stack.addWidget(setup_view)
    stack.addWidget(home_view)
    stack.setCurrentWidget(splash_view)

    settings_modal = SettingsModal(host=window.body)
    settings_modal.general_tab.apply_saved(
        cfg.download_dir, cfg.quality_preference, cfg.turbo_enabled
    )
    home_view.settings_requested.connect(settings_modal.open_modal)

    def _on_theme_changed(pal: ThemePalette) -> None:
        cfg.theme = pal.key
        save_config(cfg)

    def _on_dir_changed(path: Path) -> None:
        cfg.download_dir = str(path)
        save_config(cfg)

    def _on_quality_changed(code: str) -> None:
        cfg.quality_preference = code
        save_config(cfg)

    def _on_turbo_changed(enabled: bool) -> None:
        cfg.turbo_enabled = enabled
        save_config(cfg)

    theme_manager.theme_changed.connect(_on_theme_changed)
    settings_modal.general_tab.download_dir_changed.connect(_on_dir_changed)
    settings_modal.general_tab.quality_pref_changed.connect(_on_quality_changed)
    settings_modal.general_tab.turbo_changed.connect(_on_turbo_changed)

    advanced_modal = AdvancedModal(host=window.body, options=advanced_options)
    home_view.advanced_requested.connect(advanced_modal.open_modal)
    advanced_modal.options_changed.connect(lambda _opts: home_view.sync_advanced_pills())

    def _open_home(results: dict[str, DepResult]) -> None:
        cfg.setup_done = True
        save_config(cfg)
        settings_modal.sync_deps(results)
        stack.setCurrentWidget(home_view)
        home_view.focus_input()

    setup_view.setup_completed.connect(_open_home)

    boot_worker = QuickCheckWorker(parent=window)

    def _on_boot_checked(results: dict[str, DepResult]) -> None:
        splash_view.stop_animation()
        settings_modal.sync_deps(results)
        missing_critical = any(
            r.required and r.status != DepStatus.OK for r in results.values()
        )
        if not cfg.setup_done or missing_critical:
            stack.setCurrentWidget(setup_view)
            setup_view.start_check()
        else:
            stack.setCurrentWidget(home_view)
            home_view.focus_input()

    boot_worker.completed.connect(_on_boot_checked)

    def _start_boot() -> None:
        splash_view.start_animation()
        boot_worker.start()

    _center_on_screen(window)
    window.show()
    QTimer.singleShot(0, _start_boot)

    return app.exec()
