"""OS-agnostic path, binary lookup, and platform target resolution."""

from __future__ import annotations

import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths


def managed_bin_dir() -> Path:
    """Return Hoard's user-writable managed binary directory (OS-agnostic)."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    root = Path(base) if base else (Path.home() / ".hoard")
    bin_dir = root / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    return bin_dir


def temp_work_dir(custom_dir: str = "") -> Path:
    """Return OS-agnostic on-disk cache directory for transient download fragments."""
    if custom_dir.strip():
        try:
            custom = Path(custom_dir.strip())
            custom.mkdir(parents=True, exist_ok=True)
            return custom
        except OSError:
            pass
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)
    root = Path(base) if base else (Path.home() / ".cache" / "Hoard")
    work_dir = root / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    return work_dir


def executable_name(base: str) -> str:
    """Append .exe on Windows; keep bare name on POSIX."""
    if sys.platform == "win32" and not base.lower().endswith(".exe"):
        return f"{base}.exe"
    return base


def find_binary(name: str, bin_dir: Path | None = None) -> tuple[Path | None, str]:
    """Locate a binary in system PATH first, then Hoard's managed bin dir."""
    system_hit = shutil.which(name)
    if system_hit:
        return Path(system_hit), "sistema"

    target_dir = bin_dir or managed_bin_dir()
    candidate = target_dir / executable_name(name)
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return candidate, "hoard"

    return None, ""


def make_executable(path: Path) -> None:
    """Ensure executable permissions on POSIX systems."""
    if sys.platform != "win32":
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def subprocess_creation_flags() -> int:
    """Hide console flash on Windows; no-op on Linux/macOS."""
    if sys.platform == "win32":
        return getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return 0


def platform_target() -> tuple[str, str]:
    """Return normalized (os_name, arch) pair across Linux, macOS, Windows."""
    if sys.platform.startswith("linux"):
        os_name = "linux"
    elif sys.platform == "darwin":
        os_name = "darwin"
    elif sys.platform == "win32":
        os_name = "windows"
    else:
        os_name = sys.platform

    raw_arch = platform.machine().lower()
    if raw_arch in ("x86_64", "amd64"):
        arch = "x86_64"
    elif raw_arch in ("arm64", "aarch64"):
        arch = "arm64"
    else:
        arch = raw_arch

    return os_name, arch
