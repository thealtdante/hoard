"""Cross-platform yt-dlp update checker and one-click updater."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable

from PySide6.QtCore import QThread, Signal

from baixar.config import default_ssl_context
from baixar.deps.checker import DEPENDENCY_SPECS, check_dependency
from baixar.deps.installer import _install_yt_dlp
from baixar.deps.paths import managed_bin_dir, subprocess_creation_flags
from baixar.deps.types import DepResult

_LATEST_API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
_USER_AGENT = "Hoard/0.1 (+https://github.com/hoard-app)"


def _parse_ver_tuple(raw: str) -> tuple[int, ...]:
    nums: list[int] = []
    for part in raw.strip().lstrip("v").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        if digits:
            nums.append(int(digits))
    return tuple(nums)


def check_yt_dlp_update(current_version: str) -> str | None:
    """Return latest yt-dlp tag if newer than current_version, else None."""
    if not current_version:
        return None
    req = urllib.request.Request(
        _LATEST_API,
        headers={"User-Agent": _USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=4.0, context=default_ssl_context()) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (OSError, urllib.error.URLError, json.JSONDecodeError, ValueError):
        return None

    latest = str(data.get("tag_name") or "").strip().lstrip("v")
    if not latest:
        return None
    cur_t = _parse_ver_tuple(current_version)
    lat_t = _parse_ver_tuple(latest)
    if cur_t and lat_t and lat_t > cur_t:
        return latest
    return None


def update_yt_dlp(
    current_dep: DepResult | None,
    on_progress: Callable[[int], None] | None = None,
) -> DepResult:
    """Update yt-dlp across pip, managed bin, or read-only system installs."""
    bin_dir = managed_bin_dir()
    yt_spec = next(s for s in DEPENDENCY_SPECS if s.key == "yt-dlp")

    if current_dep and current_dep.source.startswith("python"):
        if getattr(sys, "frozen", False):
            _install_yt_dlp(bin_dir, on_progress)
        else:
            if on_progress:
                on_progress(35)
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", "--upgrade", "yt-dlp[curl-cffi]"],
                capture_output=True,
                text=True,
                check=False,
                creationflags=subprocess_creation_flags(),
            )
            if proc.returncode != 0:
                # Fallback to managed portable binary if pip upgrade fails
                _install_yt_dlp(bin_dir, on_progress)
            elif on_progress:
                on_progress(100)
    elif current_dep and current_dep.source == "sistema" and current_dep.path is not None:
        if on_progress:
            on_progress(35)
        proc = subprocess.run(
            [str(current_dep.path), "-U"],
            capture_output=True,
            text=True,
            check=False,
            creationflags=subprocess_creation_flags(),
        )
        if proc.returncode != 0:
            # System binary is read-only (e.g. /usr/bin/yt-dlp): install latest in managed bin
            _install_yt_dlp(bin_dir, on_progress)
        elif on_progress:
            on_progress(100)
    else:
        _install_yt_dlp(bin_dir, on_progress)

    return check_dependency(yt_spec, bin_dir)


class YtDlpUpdateCheckWorker(QThread):
    """Checks GitHub Releases silently on startup for a newer yt-dlp version."""

    update_available = Signal(str)

    def __init__(self, current_version: str, parent=None) -> None:
        super().__init__(parent)
        self._current_version = current_version

    def run(self) -> None:
        latest = check_yt_dlp_update(self._current_version)
        if latest and not self.isInterruptionRequested():
            self.update_available.emit(latest)


class YtDlpUpdateWorker(QThread):
    """Runs yt-dlp update asynchronously with progress signals."""

    progress_changed = Signal(int)
    completed = Signal(object, str)

    def __init__(self, current_dep: DepResult | None, parent=None) -> None:
        super().__init__(parent)
        self._current_dep = current_dep

    def run(self) -> None:
        try:
            updated = update_yt_dlp(self._current_dep, on_progress=self.progress_changed.emit)
            self.completed.emit(updated, "")
        except Exception as exc:  # noqa: BLE001
            self.completed.emit(None, str(exc)[:100])
