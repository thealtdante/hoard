"""Application entry point — wires top-level capabilities only."""

from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QStackedWidget, QSystemTrayIcon

from baixar.assets import icon_path
from baixar.config import load_config, save_config, setup_logging
from baixar.deps import (
    DepResult,
    DepStatus,
    QuickCheckWorker,
    YtDlpUpdateCheckWorker,
    YtDlpUpdateWorker,
)
from baixar.downloader import DownloadRequest, DownloadResult, DownloadWorker
from baixar.home_ui import AdvancedModal, AdvancedOptions, HomeView
from baixar.i18n import i18n
from baixar.installer import install_native_app, uninstall_native_app
from baixar.settings_ui import SettingsModal
from baixar.setup_ui import SetupView, SplashView
from baixar.theme import ThemePalette, theme_manager
from baixar.updater import AppUpdateController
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
    if len(sys.argv) >= 2 and sys.argv[1] == "--yt-dlp-cli":
        import yt_dlp

        return int(yt_dlp.main(sys.argv[2:]) or 0)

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
    setup_logging()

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
    i18n.set_language(cfg.language)

    window = FramelessWindow(title="Hoard")
    if not app_icon.isNull():
        window.setWindowIcon(app_icon)
    stack = QStackedWidget(window.body)
    window.content_layout.addWidget(stack)

    splash_view = SplashView(parent=stack)
    setup_view = SetupView(parent=stack)
    advanced_options = AdvancedOptions(cookies_source=cfg.default_cookies)
    home_view = HomeView(advanced_options=advanced_options, parent=stack)
    home_view.set_defaults(
        cfg.default_mode,
        cfg.default_video_format,
        cfg.default_audio_format,
        cfg.quality_preference,
        cfg.audio_quality_preference,
    )
    home_view.sync_advanced_pills()

    stack.addWidget(splash_view)
    stack.addWidget(setup_view)
    stack.addWidget(home_view)
    stack.setCurrentWidget(splash_view)

    settings_modal = SettingsModal(host=window.body)
    settings_modal.general_tab.apply_saved(cfg)
    settings_modal.downloads_tab.apply_saved(cfg)
    settings_modal.network_tab.apply_saved(cfg.rate_limit, cfg.proxy_url)
    settings_modal.about_tab.set_auto_update(cfg.auto_update)
    home_view.settings_requested.connect(settings_modal.open_modal)

    update_controller = AppUpdateController(host=window.body, enabled=cfg.auto_update, parent=window)
    settings_modal.about_tab.auto_update_changed.connect(
        lambda e: (_save_attr("auto_update", e), update_controller.set_enabled(e))
    )

    deps_state: dict[str, DepResult] = {}
    active_worker: list[DownloadWorker | None] = [None]
    update_check_worker: list[YtDlpUpdateCheckWorker | None] = [None]
    update_worker: list[YtDlpUpdateWorker | None] = [None]
    tray_available = QSystemTrayIcon.isSystemTrayAvailable()

    def _update_deps(results: dict[str, DepResult]) -> None:
        deps_state.clear()
        deps_state.update(results)

    settings_modal.deps_tab.deps_updated.connect(_update_deps)

    def _save_attr(attr: str, value) -> None:
        setattr(cfg, attr, value)
        save_config(cfg)

    def _on_theme_changed(pal: ThemePalette) -> None:
        _save_attr("theme", pal.key)

    def _on_default_format(mode: str, fmt: str) -> None:
        attr = "default_audio_format" if mode == "audio" else "default_video_format"
        _save_attr(attr, fmt)
        home_view.set_defaults(
            cfg.default_mode,
            cfg.default_video_format,
            cfg.default_audio_format,
            cfg.quality_preference,
            cfg.audio_quality_preference,
        )

    def _on_cookies_changed(source: str) -> None:
        _save_attr("default_cookies", source)
        advanced_options.cookies_source = source
        home_view.sync_advanced_pills()

    def _on_tray_pref_changed(enabled: bool) -> None:
        _save_attr("minimize_to_tray", enabled)
        window.set_hide_to_tray(enabled and tray_available)

    theme_manager.theme_changed.connect(_on_theme_changed)
    gen = settings_modal.general_tab
    gen.language_changed.connect(lambda lang: _save_attr("language", lang))
    gen.minimize_to_tray_changed.connect(_on_tray_pref_changed)

    dl = settings_modal.downloads_tab
    dl.download_dir_changed.connect(lambda p: _save_attr("download_dir", str(p)))
    dl.cache_dir_changed.connect(lambda p: _save_attr("cache_dir", str(p)))
    dl.default_mode_changed.connect(lambda m: (_save_attr("default_mode", m), _on_default_format(m, cfg.default_audio_format if m == "audio" else cfg.default_video_format)))
    dl.default_format_changed.connect(_on_default_format)
    dl.quality_pref_changed.connect(lambda q: (_save_attr("quality_preference", q), home_view.set_default_quality(q, "video")))
    dl.audio_quality_pref_changed.connect(lambda q: (_save_attr("audio_quality_preference", q), home_view.set_default_quality(q, "audio")))
    dl.filename_preset_changed.connect(lambda p: _save_attr("filename_preset", p))
    dl.default_cookies_changed.connect(_on_cookies_changed)
    dl.turbo_changed.connect(lambda e: _save_attr("turbo_enabled", e))

    net = settings_modal.network_tab
    net.rate_limit_changed.connect(lambda r: _save_attr("rate_limit", r))
    net.proxy_changed.connect(lambda p: _save_attr("proxy_url", p))

    advanced_modal = AdvancedModal(host=window.body, options=advanced_options)
    home_view.advanced_requested.connect(
        lambda: advanced_modal.open_modal(home_view.current_url, deps_state)
    )
    advanced_modal.options_changed.connect(lambda _opts: home_view.sync_advanced_pills())

    def _start_ytdlp_update_check() -> None:
        yt_dep = deps_state.get("yt-dlp")
        if yt_dep is None or not yt_dep.version or update_check_worker[0] is not None:
            return
        checker = YtDlpUpdateCheckWorker(yt_dep.version, parent=window)
        update_check_worker[0] = checker
        checker.update_available.connect(home_view.update_banner.show_update)
        checker.start()

    def _on_banner_update_requested() -> None:
        if update_worker[0] is not None and update_worker[0].isRunning():
            return
        home_view.update_banner.set_updating(None)
        worker = YtDlpUpdateWorker(deps_state.get("yt-dlp"), parent=window)
        update_worker[0] = worker
        worker.progress_changed.connect(home_view.update_banner.set_updating)

        def _on_updated(res: DepResult | None, err: str) -> None:
            update_worker[0] = None
            if res is not None:
                deps_state[res.key] = res
                settings_modal.sync_deps(deps_state)
                home_view.update_banner.show_done(res.version)
            else:
                home_view.update_banner.show_done("", err or "erro")

        worker.completed.connect(_on_updated)
        worker.start()

    home_view.ytdlp_update_requested.connect(_on_banner_update_requested)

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
            output_dir=settings_modal.downloads_tab.download_dir,
            turbo_enabled=settings_modal.downloads_tab.turbo_enabled,
            advanced=deepcopy(advanced_options),
            batch_file=batch_file,
            filename_preset=cfg.filename_preset,
            rate_limit=cfg.rate_limit,
            proxy_url=cfg.proxy_url,
        )
        worker = DownloadWorker(
            req,
            deps_state,
            cache_dir=settings_modal.downloads_tab.cache_dir,
            parent=window,
        )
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
        for bg in (boot_worker, update_check_worker[0], update_worker[0]):
            if bg is not None and bg.isRunning():
                bg.requestInterruption()
                bg.wait(1000)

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
        _toggle_window() if cmd == "toggle" else _show_window()

    def _quit_app() -> None:
        window.set_hide_to_tray(False)
        app.quit()

    bridge.command_received.connect(_on_ipc_command)
    window.quit_requested.connect(_quit_app)
    app.aboutToQuit.connect(_cleanup_on_quit)

    if tray_available:
        tray = HoardTrayIcon(window)
        tray.toggle_requested.connect(_toggle_window)
        tray.quit_requested.connect(_quit_app)
        tray.show()
        window.set_hide_to_tray(cfg.minimize_to_tray)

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
        _start_ytdlp_update_check()
        update_controller.check_now()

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
            _start_ytdlp_update_check()
        update_controller.check_now()

    boot_worker.completed.connect(_on_boot_checked)

    _center_on_screen(window)
    if not start_minimized:
        window.show()
    QTimer.singleShot(0, lambda: (splash_view.start_animation(), boot_worker.start()))

    return app.exec()
