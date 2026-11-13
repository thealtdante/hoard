"""Lightweight cross-platform yt-dlp metadata probe for media duration."""

from __future__ import annotations

import json
import subprocess

from PySide6.QtCore import QThread, Signal

from baixar.deps import DepResult
from baixar.deps.paths import subprocess_creation_flags
from baixar.downloader.command import _build_env, _resolve_js_runtime_arg, _resolve_yt_dlp_base


def probe_media_duration(
    url: str,
    deps: dict[str, DepResult],
    cookies_source: str = "none",
    cookies_file: str = "",
) -> float | None:
    """Fetch total media duration in seconds without downloading the file."""
    clean_url = url.strip()
    if not clean_url:
        return None

    argv = _resolve_yt_dlp_base(deps) + [
        "--dump-single-json",
        "--no-playlist",
        "--skip-download",
        "--no-warnings",
        "--no-color",
    ]
    argv += _resolve_js_runtime_arg(deps)

    if cookies_source == "file" and cookies_file.strip():
        argv += ["--cookies", cookies_file.strip()]
    elif cookies_source not in ("", "none", "file"):
        argv += ["--cookies-from-browser", cookies_source]

    argv.append(clean_url)

    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15.0,
            check=False,
            env=_build_env(deps),
            creationflags=subprocess_creation_flags(),
        )
    except (OSError, subprocess.SubprocessError):
        return None

    if proc.returncode != 0 or not proc.stdout:
        return None

    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        dur = data.get("duration")
        if isinstance(dur, (int, float)) and dur > 0:
            return float(dur)
    return None


class DurationProbeWorker(QThread):
    """Asynchronously probes media duration for the interactive clip slider."""

    duration_found = Signal(str, float)
    probe_failed = Signal(str)

    def __init__(
        self,
        url: str,
        deps: dict[str, DepResult],
        cookies_source: str = "none",
        cookies_file: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._url = url.strip()
        self._deps = dict(deps)
        self._cookies_source = cookies_source
        self._cookies_file = cookies_file

    def run(self) -> None:
        duration = probe_media_duration(
            self._url,
            self._deps,
            cookies_source=self._cookies_source,
            cookies_file=self._cookies_file,
        )
        if self.isInterruptionRequested():
            return
        if duration is not None and duration > 0:
            self.duration_found.emit(self._url, duration)
        else:
            self.probe_failed.emit(self._url)
