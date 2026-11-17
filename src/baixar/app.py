"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QStackedWidget, QSystemTrayIcon

from baixar.assets import icon_path
from baixar.config import load_config, save_config
from baixar.deps import DepResult, DepStatus, QuickCheckWorker
from baixar.downloader import DownloadRequest, DownloadResult, DownloadWorker
from baixar.home_ui import AdvancedModal, AdvancedOptions, HomeView
from baixar.installer import install_native_app, uninstall_native_app
from baixar.settings_ui import SettingsModal
from baixar.setup_ui import SetupView, SplashView
from baixar.theme import ThemePalette, theme_manager
from baixar.window import FramelessWindow, HoardTrayIcon, SingleInstanceBridge


def _center_on_screen(window: FramelessWindow) -> None:
    screen = window.screen() or QApplication.primaryScreen()
    if screen is None:
        return
    geometry = screen.availableGeometry()
    frame = window.frameGeometry()
    frame.moveCenter(geometry.center())
    window.move(frame.topLeft())


def main() -> int:
    args = set(sys.argv[1:])
    if "--install" in args:
        installed = install_native_app()
        for item in installed:
            print(item)
        return 0 if installed else 1
    if "--uninstall" in args:
        for item in uninstall_native_app():
            print(item)
        return 0

    toggle_mode = "--toggle" in args
    start_minimized = "--minimized" in args

    app = QApplication(sys.argv)
    app.setApplicationName("Hoard")
    app.setOrganizationName("Hoard")
    app.setDesktopFileName("hoard")

    app_icon_file = icon_path("app-icon-3d.png")
    app_icon = QIcon(str(app_icon_file)) if app_icon_file.is_file() else QIcon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    bridge = SingleInstanceBridge()
    if bridge.try_send_to_existing("toggle" if toggle_mode else "show"):
        return 0
    bridge.start_listening()

    cfg = load_config()
    theme_manager.set_theme(cfg.theme)

    window = FramelessWindow(title="Hoard")
    if not app_icon.isNull():
        window.setWindowIcon(app_icon)
    stack = QStackedWidget(window.body)
    window.content_layout.addWidget(stack)

    splash_view = SplashView(parent=stack)
    setup_view = SetupView(parent=stack)
    advanced_options = AdvancedOptions()
    home_view = HomeView(advanced_options=advanced_options, parent=stack)
    home_view.set_default_quality(cfg.quality_preference)

    stack.addWidget(splash_view)
    stack.addWidget(setup_view)
    stack.addWidget(home_view)
    stack.setCurrentWidget(splash_view)

    settings_modal = SettingsModal(host=window.body)
    settings_modal.general_tab.apply_saved(
        cfg.download_dir, cfg.quality_preference, cfg.turbo_enabled
    )
    home_view.settings_requested.connect(settings_modal.open_modal)

    deps_state: dict[str, DepResult] = {}
    active_worker: list[DownloadWorker | None] = [None]

    def _update_deps(results: dict[str, DepResult]) -> None:
        deps_state.clear()
        deps_state.update(results)

    settings_modal.deps_tab.deps_updated.connect(_update_deps)

    def _on_theme_changed(pal: ThemePalette) -> None:
        cfg.theme = pal.key
        save_config(cfg)

    def _on_dir_changed(path: Path) -> None:
        cfg.download_dir = str(path)
        save_config(cfg)

    def _on_quality_changed(code: str) -> None:
        cfg.quality_preference = code
        save_config(cfg)
        home_view.set_default_quality(code)

    def _on_turbo_changed(enabled: bool) -> None:
        cfg.turbo_enabled = enabled
        save_config(cfg)

    theme_manager.theme_changed.connect(_on_theme_changed)
    settings_modal.general_tab.download_dir_changed.connect(_on_dir_changed)
    settings_modal.general_tab.quality_pref_changed.connect(_on_quality_changed)
    settings_modal.general_tab.turbo_changed.connect(_on_turbo_changed)

    advanced_modal = AdvancedModal(host=window.body, options=advanced_options)
    home_view.advanced_requested.connect(
        lambda: advanced_modal.open_modal(home_view.current_url, deps_state)
    )
    advanced_modal.options_changed.connect(lambda _opts: home_view.sync_advanced_pills())

    def _on_download_requested(
        url: str,
        mode: str,
        fmt: str,
        quality: str,
        batch_file: Path | None,
    ) -> None:
        if active_worker[0] is not None and active_worker[0].isRunning():
            return

        req = DownloadRequest(
            url=url,
            mode=mode,
            fmt=fmt,
            quality=quality,
            output_dir=settings_modal.general_tab.download_dir,
            turbo_enabled=settings_modal.general_tab.turbo_enabled,
            advanced=deepcopy(advanced_options),
            batch_file=batch_file,
        )
        worker = DownloadWorker(req, deps_state, parent=window)
        active_worker[0] = worker
        home_view.set_downloading(True)
        worker.progress_changed.connect(home_view.update_progress)

        def _on_done(res: DownloadResult) -> None:
            active_worker[0] = None
            home_view.show_download_result(res)

        worker.completed.connect(_on_done)
        worker.start()

    def _on_cancel_requested() -> None:
        worker = active_worker[0]
        if worker is not None and worker.isRunning():
            worker.cancel()

    def _cleanup_on_quit() -> None:
        worker = active_worker[0]
        if worker is not None and worker.isRunning():
            worker.cancel()
            worker.wait(1500)
        if boot_worker.isRunning():
            boot_worker.requestInterruption()
            boot_worker.wait(1000)

    def _show_window() -> None:
        if window.isMinimized():
            window.showNormal()
        else:
            window.show()
        window.raise_()
        window.activateWindow()
        if stack.currentWidget() is home_view:
            home_view.focus_input()

    def _toggle_window() -> None:
        if window.isVisible() and not window.isMinimized() and window.isActiveWindow():
            window.hide()
        else:
            _show_window()

    def _on_ipc_command(cmd: str) -> None:
        if cmd == "toggle":
            _toggle_window()
        else:
            _show_window()

    def _quit_app() -> None:
        window.set_hide_to_tray(False)
        app.quit()

    bridge.command_received.connect(_on_ipc_command)
    window.quit_requested.connect(_quit_app)
    app.aboutToQuit.connect(_cleanup_on_quit)

    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = HoardTrayIcon(window)
        tray.toggle_requested.connect(_toggle_window)
        tray.quit_requested.connect(_quit_app)
        tray.show()
        window.set_hide_to_tray(True)

    home_view.download_requested.connect(_on_download_requested)
    home_view.cancel_requested.connect(_on_cancel_requested)

    def _open_home(results: dict[str, DepResult]) -> None:
        cfg.setup_done = True
        save_config(cfg)
        _update_deps(results)
        settings_modal.sync_deps(results)
        stack.setCurrentWidget(home_view)
        if window.isVisible():
            home_view.focus_input()

    setup_view.setup_completed.connect(_open_home)

    boot_worker = QuickCheckWorker(parent=window)

    def _on_boot_checked(results: dict[str, DepResult]) -> None:
        splash_view.stop_animation()
        _update_deps(results)
        settings_modal.sync_deps(results)
        missing_critical = any(
            r.required and r.status != DepStatus.OK for r in results.values()
        )
        if not cfg.setup_done or missing_critical:
            stack.setCurrentWidget(setup_view)
            setup_view.start_check()
        else:
            stack.setCurrentWidget(home_view)
            if window.isVisible():
                home_view.focus_input()

    boot_worker.completed.connect(_on_boot_checked)

    def _start_boot() -> None:
        splash_view.start_animation()
        boot_worker.start()

    _center_on_screen(window)
    if not start_minimized:
        window.show()
    QTimer.singleShot(0, _start_boot)

    return app.exec()
