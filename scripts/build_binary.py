"""Cross-platform PyInstaller build script (intended for CI release builds)."""

from __future__ import annotations

import ctypes.util
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
ENTRY = SRC / "baixar" / "__main__.py"
ICONS_DIR = SRC / "baixar" / "assets" / "icons"


def _find_linux_shared_lib(soname: str) -> Path | None:
    """Locate a Linux shared library via ldconfig without hardcoded OS paths."""
    res = subprocess.run(["ldconfig", "-p"], capture_output=True, text=True, check=False)
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            if soname in line and "=>" in line:
                candidate = Path(line.split("=>", 1)[1].strip())
                if candidate.is_file():
                    return candidate
    found = ctypes.util.find_library(soname.removeprefix("lib").split(".so", 1)[0])
    if found:
        p = Path(found)
        if p.is_file():
            return p
    return None


def main() -> int:
    sep = ";" if os.name == "nt" else ":"
    system = platform.system().lower()

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "Hoard",
        "--paths",
        str(SRC),
        "--add-data",
        f"{ICONS_DIR}{sep}baixar/assets/icons",
        "--collect-all",
        "yt_dlp",
        "--collect-all",
        "curl_cffi",
        "--collect-all",
        "certifi",
        "--collect-all",
        "truststore",
        "--hidden-import",
        "mutagen",
    ]

    if system == "darwin":
        cmd.append("--onedir")
    else:
        cmd.append("--onefile")

    if system == "linux":
        x11_libs = (
            "libxcb-cursor.so.0",
            "libxcb-icccm.so.4",
            "libxcb-image.so.0",
            "libxcb-keysyms.so.1",
            "libxcb-render-util.so.0",
            "libxcb-shape.so.0",
            "libxkbcommon-x11.so.0",
        )
        for soname in x11_libs:
            lib_path = _find_linux_shared_lib(soname)
            if lib_path is not None:
                cmd += ["--add-binary", f"{lib_path}{sep}."]

    icon_png = ICONS_DIR / "app-icon-3d.png"
    if icon_png.is_file():
        cmd += ["--icon", str(icon_png)]

    cmd.append(str(ENTRY))
    print("Running:", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(ROOT), check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
