"""Cross-platform native desktop registration (Linux XDG/KDE, macOS .app, Windows Start Menu)."""

from __future__ import annotations

import os
import plistlib
import shutil
import stat
import subprocess
import sys
from pathlib import Path

from baixar.assets import icon_path
from baixar.deps.paths import subprocess_creation_flags
from baixar.installer.shortcuts import register_linux_shortcut, unregister_linux_shortcut


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _launch_target(exe: Path) -> Path:
    appimage = os.environ.get("APPIMAGE", "").strip()
    if _is_frozen() and appimage:
        return Path(appimage)
    return exe


def _exec_line(target: Path) -> str:
    return f'"{target}"' if _is_frozen() else f'"{target}" -m baixar'


def _xdg_data_home() -> Path:
    raw = os.environ.get("XDG_DATA_HOME", "").strip()
    return Path(raw) if raw else (Path.home() / ".local" / "share")


def _linux_desktop_entry(exec_cmd: str, icon_name: str = "hoard") -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Version=1.0\n"
        "Name=Hoard\n"
        "GenericName=Media Downloader\n"
        "Comment=Downloader leve e multiplataforma de vídeos e áudios\n"
        f"Exec={exec_cmd}\n"
        f"Icon={icon_name}\n"
        "Terminal=false\n"
        "Categories=AudioVideo;Network;Utility;\n"
        "Keywords=download;video;audio;yt-dlp;hoard;youtube;instagram;tiktok;\n"
        "StartupWMClass=Hoard\n"
        "Actions=Toggle;\n"
        "\n"
        "[Desktop Action Toggle]\n"
        "Name=Mostrar / Ocultar Hoard\n"
        f"Exec={exec_cmd} --toggle\n"
        "X-KDE-Shortcuts=Ctrl+Alt+H\n"
    )


def _install_linux(python_exe: Path) -> list[Path]:
    data_home = _xdg_data_home()
    apps_dir = data_home / "applications"
    icon_256_dir = data_home / "icons" / "hicolor" / "256x256" / "apps"
    icon_512_dir = data_home / "icons" / "hicolor" / "512x512" / "apps"
    stale_svg = data_home / "icons" / "hicolor" / "scalable" / "apps" / "hoard.svg"
    bin_dir = Path.home() / ".local" / "bin"

    for d in (apps_dir, icon_256_dir, icon_512_dir, bin_dir):
        d.mkdir(parents=True, exist_ok=True)

    if stale_svg.exists():
        stale_svg.unlink()

    installed: list[Path] = []

    png_src = icon_path("app-icon-3d.png")
    if png_src.is_file():
        for icon_dir in (icon_256_dir, icon_512_dir):
            png_dst = icon_dir / "hoard.png"
            shutil.copy2(png_src, png_dst)
            installed.append(png_dst)

    target = _launch_target(python_exe)
    exec_cmd = _exec_line(target)
    launcher = bin_dir / "hoard"
    try:
        same_file = launcher.exists() and launcher.resolve() == target.resolve()
    except OSError:
        same_file = False
    is_existing_binary = False
    if launcher.is_file():
        try:
            is_existing_binary = launcher.read_bytes()[:4] == b"\x7fELF"
        except OSError:
            pass
    if not same_file and not is_existing_binary:
        launcher.write_text(
            f'#!/usr/bin/env sh\nexec {exec_cmd} "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    if not is_existing_binary or same_file:
        installed.append(launcher)

    desktop_file = apps_dir / "hoard.desktop"
    desktop_file.write_text(
        _linux_desktop_entry(exec_cmd),
        encoding="utf-8",
    )
    installed.append(desktop_file)

    # Clear KDE icon cache if present so dock/KRunner pick up the new transparent PNG
    kde_cache = Path.home() / ".cache" / "icon-cache.kcache"
    if kde_cache.is_file():
        try:
            kde_cache.unlink()
        except OSError:
            pass

    # Refresh desktop/icon/KDE KRunner caches when available (best-effort)
    for cmd in (
        ["update-desktop-database", str(apps_dir)],
        ["gtk-update-icon-cache", "-f", "-t", str(data_home / "icons" / "hicolor")],
        ["kbuildsycoca6"],
        ["kbuildsycoca5"],
    ):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, capture_output=True, check=False)

    register_linux_shortcut(exec_cmd)
    return installed


def _uninstall_linux() -> list[Path]:
    data_home = _xdg_data_home()
    targets = [
        data_home / "applications" / "hoard.desktop",
        data_home / "icons" / "hicolor" / "256x256" / "apps" / "hoard.png",
        data_home / "icons" / "hicolor" / "scalable" / "apps" / "hoard.svg",
        Path.home() / ".local" / "bin" / "hoard",
    ]
    removed: list[Path] = []
    for t in targets:
        if t.exists():
            t.unlink()
            removed.append(t)
    for cmd in (["update-desktop-database", str(data_home / "applications")], ["kbuildsycoca6"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, capture_output=True, check=False)
    unregister_linux_shortcut()
    return removed


def _install_macos(python_exe: Path) -> list[Path]:
    app_bundle = Path.home() / "Applications" / "Hoard.app"
    macos_dir = app_bundle / "Contents" / "MacOS"
    res_dir = app_bundle / "Contents" / "Resources"
    macos_dir.mkdir(parents=True, exist_ok=True)
    res_dir.mkdir(parents=True, exist_ok=True)

    installed: list[Path] = []
    png_src = icon_path("app-icon-3d.png")
    if png_src.is_file():
        png_dst = res_dir / "hoard.png"
        shutil.copy2(png_src, png_dst)
        installed.append(png_dst)

    exec_file = macos_dir / "Hoard"
    exec_file.write_text(
        f'#!/usr/bin/env sh\nexec {_exec_line(python_exe)} "$@"\n',
        encoding="utf-8",
    )
    exec_file.chmod(exec_file.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    installed.append(exec_file)

    plist_path = app_bundle / "Contents" / "Info.plist"
    plist_data = {
        "CFBundleName": "Hoard",
        "CFBundleDisplayName": "Hoard",
        "CFBundleIdentifier": "br.com.internetdozero.hoard",
        "CFBundleVersion": "0.1.1",
        "CFBundleShortVersionString": "0.1.1",
        "CFBundleExecutable": "Hoard",
        "CFBundleIconFile": "hoard.png",
        "CFBundlePackageType": "APPL",
        "NSHighResolutionCapable": True,
    }
    plist_path.write_bytes(plistlib.dumps(plist_data))
    installed.append(plist_path)
    return installed


def _uninstall_macos() -> list[Path]:
    app_bundle = Path.home() / "Applications" / "Hoard.app"
    if app_bundle.exists():
        shutil.rmtree(app_bundle)
        return [app_bundle]
    return []


def _install_windows(python_exe: Path) -> list[Path]:
    appdata = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    start_menu = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    start_menu.mkdir(parents=True, exist_ok=True)

    if _is_frozen():
        target_exe = python_exe
        win_args = ""
    else:
        pythonw = python_exe.with_name("pythonw.exe")
        target_exe = pythonw if pythonw.is_file() else python_exe
        win_args = "-m baixar"
    shortcut = start_menu / "Hoard.lnk"

    icon_dst = appdata / "Hoard" / "hoard.ico"
    icon_dst.parent.mkdir(parents=True, exist_ok=True)
    png_src = icon_path("app-icon-3d.png")
    if png_src.is_file():
        from PySide6.QtGui import QImage

        img = QImage(str(png_src))
        if not img.isNull():
            img.save(str(icon_dst), "ICO")

    ps_script = (
        "$s=(New-Object -COM WScript.Shell).CreateShortcut('{lnk}');"
        "$s.TargetPath='{exe}';"
        "$s.Arguments='{args}';"
        "$s.Hotkey='CTRL+ALT+H';"
        "$s.IconLocation='{ico}';"
        "$s.Save()"
    ).format(
        lnk=str(shortcut).replace("'", "''"),
        exe=str(target_exe).replace("'", "''"),
        args=win_args,
        ico=str(icon_dst).replace("'", "''"),
    )
    if shutil.which("powershell"):
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            check=False,
            creationflags=subprocess_creation_flags(),
        )
    return [shortcut] if shortcut.exists() else []


def _uninstall_windows() -> list[Path]:
    appdata = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    shortcut = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Hoard.lnk"
    if shortcut.exists():
        shortcut.unlink()
        return [shortcut]
    return []


def is_native_installed() -> bool:
    """Return True if Hoard already has a system launcher/installer entry."""
    if sys.platform.startswith("linux"):
        return (
            (_xdg_data_home() / "applications" / "hoard.desktop").is_file()
            or Path("/usr/share/applications/hoard.desktop").is_file()
        )
    if sys.platform == "darwin":
        return (
            (Path.home() / "Applications" / "Hoard.app").is_dir()
            or Path("/Applications/Hoard.app").is_dir()
        )
    if sys.platform == "win32":
        appdata = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
        lnk = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Hoard.lnk"
        inno_unins = Path(sys.executable).resolve().parent / "unins000.exe"
        return lnk.is_file() or inno_unins.is_file()
    return False


def install_native_app(python_exe: Path | None = None) -> list[Path]:
    """Register Hoard as a native desktop application on Linux, macOS, or Windows."""
    exe = python_exe or Path(os.path.abspath(sys.executable))
    if sys.platform.startswith("linux"):
        return _install_linux(exe)
    if sys.platform == "darwin":
        return _install_macos(exe)
    if sys.platform == "win32":
        return _install_windows(exe)
    return []


def uninstall_native_app() -> list[Path]:
    """Remove native desktop registration for the current OS."""
    if sys.platform.startswith("linux"):
        return _uninstall_linux()
    if sys.platform == "darwin":
        return _uninstall_macos()
    if sys.platform == "win32":
        return _uninstall_windows()
    return []
