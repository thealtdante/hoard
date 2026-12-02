"""Lifecycle controller wiring periodic release checks, popup, and self-update."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QWidget

from baixar.i18n import tr
from baixar.updater.checker import AppReleaseInfo, AppUpdateCheckWorker
from baixar.updater.dialog import AppUpdateDialog
from baixar.updater.installer import AppUpdateDownloadWorker, relaunch_updated_binary

CHECK_INTERVAL_MS = 30 * 60 * 1000  # 30 minutes


class AppUpdateController(QObject):
    """Coordinates startup + 30-minute update checks, popup UI, and self-update."""

    def __init__(self, host: QWidget, enabled: bool = True, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._enabled = enabled
        self._dialog = AppUpdateDialog(host=host)
        self._dialog.update_clicked.connect(self._on_update_clicked)

        self._check_worker: AppUpdateCheckWorker | None = None
        self._dl_worker: AppUpdateDownloadWorker | None = None

        self._timer = QTimer(self)
        self._timer.setInterval(CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self.check_now)
        if self._enabled:
            self._timer.start()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        if enabled:
            self._timer.start()
            self.check_now()
        else:
            self._timer.stop()

    def check_now(self) -> None:
        if not self._enabled:
            return
        if self._check_worker is not None and self._check_worker.isRunning():
            return
        if self._dl_worker is not None and self._dl_worker.isRunning():
            return
        worker = AppUpdateCheckWorker(parent=self)
        self._check_worker = worker
        worker.update_available.connect(self._on_update_available)
        worker.finished.connect(self._on_check_finished)
        worker.start()

    def _on_check_finished(self) -> None:
        self._check_worker = None

    def _on_update_available(self, release: AppReleaseInfo) -> None:
        if not self._enabled or self._dialog.isVisible():
            return
        self._dialog.open_release(release)

    def _on_update_clicked(self, release: AppReleaseInfo) -> None:
        if self._dl_worker is not None and self._dl_worker.isRunning():
            return
        self._dialog.set_downloading(None)
        worker = AppUpdateDownloadWorker(release, parent=self)
        self._dl_worker = worker
        worker.progress_changed.connect(self._dialog.set_downloading)
        worker.open_release_requested.connect(self._open_release_page)
        worker.completed.connect(self._on_download_completed)
        worker.start()

    def _open_release_page(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))
        self._dialog.set_status_message(tr("upd.open_release"), allow_close=True)

    def _on_download_completed(self, ok: bool, target_path: str, error: str) -> None:
        self._dl_worker = None
        if ok and target_path:
            self._dialog.set_status_message(tr("upd.restarting"), allow_close=False)
            QTimer.singleShot(400, lambda: self._relaunch_and_quit(Path(target_path)))
            return
        if error:
            self._dialog.set_status_message(tr("upd.error", error=error[:120]), allow_close=True)

    def _relaunch_and_quit(self, target: Path) -> None:
        relaunch_updated_binary(target)
        app = QApplication.instance()
        if app is not None:
            app.quit()
