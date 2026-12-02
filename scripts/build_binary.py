"""Cross-platform PyInstaller build script (intended for CI release builds)."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
ENTRY = SRC / "baixar" / "__main__.py"
ICONS_DIR = SRC / "baixar" / "assets" / "icons"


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
        "--hidden-import",
        "mutagen",
    ]

    if system == "darwin":
        cmd.append("--onedir")
    else:
        cmd.append("--onefile")

    icon_png = ICONS_DIR / "app-icon-3d.png"
    if icon_png.is_file() and system != "windows":
        cmd += ["--icon", str(icon_png)]

    cmd.append(str(ENTRY))
    print("Running:", " ".join(cmd))
    return subprocess.run(cmd, cwd=str(ROOT), check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
