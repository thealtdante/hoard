"""Cross-platform self-update downloader and atomic binary replacer."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from baixar import __version__
from baixar.config import default_ssl_context
from baixar.deps.paths import subprocess_creation_flags
from baixar.updater.checker import AppReleaseInfo


def resolve_self_update_target() -> Path | None:
    """Return the writable executable path when running as a frozen self-updatable binary."""
    if not getattr(sys, "frozen", False):
        return None
    if sys.platform == "darwin":
        return None

    appimage = os.environ.get("APPIMAGE", "").strip()
    target = Path(appimage) if appimage else Path(sys.executable)
    if not target.exists() or not os.access(target.parent, os.W_OK):
        return None
    return target


def relaunch_updated_binary(target: Path) -> None:
    """Launch the newly replaced binary in a detached process."""
    subprocess.Popen(
        [str(target)],
        cwd=str(target.parent),
        creationflags=subprocess_creation_flags(),
        start_new_session=(sys.platform != "win32"),
    )


class AppUpdateDownloadWorker(QThread):
    """Downloads the new release binary and atomically replaces the running executable."""

    progress_changed = Signal(int)
    open_release_requested = Signal(str)
    completed = Signal(bool, str, str)

    def __init__(self, release: AppReleaseInfo, parent=None) -> None:
        super().__init__(parent)
        self._release = release

    def run(self) -> None:
        target = resolve_self_update_target()
        if target is None or not self._release.asset_url:
            self.open_release_requested.emit(self._release.html_url)
            self.completed.emit(False, "", "")
            return

        req = urllib.request.Request(
            self._release.asset_url,
            headers={"User-Agent": f"Hoard/{__version__}"},
        )
        tmp_dir = Path(tempfile.mkdtemp(prefix="hoard-upd-", dir=str(target.parent)))
        tmp_file = tmp_dir / (self._release.asset_name or target.name)
        try:
            with urllib.request.urlopen(req, timeout=30, context=default_ssl_context()) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                with tmp_file.open("wb") as fh:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        fh.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            pct = min(100, int(downloaded * 100 / total))
                            self.progress_changed.emit(pct)

            if sys.platform == "win32":
                backup = target.with_suffix(target.suffix + ".old")
                if backup.exists():
                    backup.unlink(missing_ok=True)
                target.replace(backup)
                tmp_file.replace(target)
            else:
                mode = tmp_file.stat().st_mode
                tmp_file.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                os.replace(tmp_file, target)

            self.completed.emit(True, str(target), "")
        except (OSError, urllib.error.URLError) as exc:
            self.completed.emit(False, "", str(exc))
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
