"""GitHub Releases version check worker for Hoard self-update."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass

from PySide6.QtCore import QThread, Signal

from baixar import __version__
from baixar.config import default_ssl_context, get_logger

RELEASES_LATEST_API = "https://api.github.com/repos/thealtdante/hoard/releases/latest"


@dataclass(frozen=True)
class AppReleaseInfo:
    """Metadata for a newer GitHub release."""

    tag: str
    version: str
    html_url: str
    asset_name: str
    asset_url: str


def parse_version_tuple(raw: str) -> tuple[int, ...]:
    """Parse a semantic tag like 'v0.1.3' or '0.1.2-rc1' into integer parts."""
    cleaned = raw.strip().lstrip("vV")
    nums = [int(m) for m in re.findall(r"\d+", cleaned)]
    return tuple(nums) if nums else (0,)


def is_newer_version(latest: str, current: str) -> bool:
    """Return True when latest is strictly greater than current."""
    lat = parse_version_tuple(latest)
    cur = parse_version_tuple(current)
    width = max(len(lat), len(cur))
    lat_pad = lat + (0,) * (width - len(lat))
    cur_pad = cur + (0,) * (width - len(cur))
    return lat_pad > cur_pad


def select_release_asset(
    assets: list[dict[str, object]],
    platform_name: str | None = None,
    is_appimage: bool | None = None,
) -> tuple[str, str]:
    """Pick the best matching release binary asset for the current OS."""
    plat = platform_name or sys.platform
    appimage = bool(os.environ.get("APPIMAGE", "").strip()) if is_appimage is None else is_appimage

    if plat.startswith("linux"):
        preferred = ("Hoard-linux-x86_64.AppImage",) if appimage else ("Hoard-linux-x86_64",)
    elif plat == "win32":
        preferred = ("Hoard-windows-x86_64.exe",)
    elif plat == "darwin":
        preferred = ("Hoard-macos.dmg", "Hoard-macos.zip")
    else:
        preferred = ()

    by_name: dict[str, str] = {}
    for item in assets:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "")
        url = str(item.get("browser_download_url") or "")
        if name and url:
            by_name[name] = url

    for candidate in preferred:
        if candidate in by_name:
            return candidate, by_name[candidate]
    return "", ""


class AppUpdateCheckWorker(QThread):
    """Non-blocking background check against GitHub Releases latest API."""

    update_available = Signal(object)

    def __init__(self, current_version: str = __version__, parent=None) -> None:
        super().__init__(parent)
        self._current_version = current_version

    def run(self) -> None:
        req = urllib.request.Request(
            RELEASES_LATEST_API,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": f"Hoard/{self._current_version}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=8, context=default_ssl_context()) as resp:
                payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError, ValueError) as exc:
            get_logger().warning("App update check failed: %s", exc)
            return

        if not isinstance(payload, dict) or payload.get("draft") or payload.get("prerelease"):
            return

        tag = str(payload.get("tag_name") or "").strip()
        version = tag.lstrip("vV")
        if not version or not is_newer_version(version, self._current_version):
            return

        assets = payload.get("assets")
        asset_name, asset_url = select_release_asset(assets if isinstance(assets, list) else [])
        html_url = str(payload.get("html_url") or "https://github.com/thealtdante/hoard/releases/latest")
        self.update_available.emit(
            AppReleaseInfo(
                tag=tag,
                version=version,
                html_url=html_url,
                asset_name=asset_name,
                asset_url=asset_url,
            )
        )
