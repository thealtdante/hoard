"""Best-effort OS global shortcut registration (Ctrl+Alt+H) for Hoard."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def _xdg_config_home() -> Path:
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return Path(raw) if raw else (Path.home() / ".config")


def _kde_config_tool() -> str | None:
    for tool in ("kwriteconfig6", "kwriteconfig5"):
        if shutil.which(tool):
            return tool
    return None


def _run_quiet(cmd: list[str]) -> None:
    subprocess.run(cmd, capture_output=True, check=False)


def _register_kde_dbus() -> None:
    """Register hoard.desktop Toggle=Ctrl+Alt+H live with KDE kglobalacceld."""
    for sycoca in ("kbuildsycoca6", "kbuildsycoca5"):
        if shutil.which(sycoca):
            _run_quiet([sycoca])
            break
    if not shutil.which("gdbus"):
        return
    action = "['hoard.desktop', 'Toggle', 'Hoard', 'Mostrar / Ocultar Hoard']"
    _run_quiet([
        "gdbus", "call", "--session",
        "--dest", "org.kde.kglobalaccel",
        "--object-path", "/kglobalaccel",
        "--method", "org.kde.KGlobalAccel.doRegister",
        action,
    ])
    # 201326664 = Qt::CTRL (0x04000000) | Qt::ALT (0x08000000) | Qt::Key_H (0x48)
    _run_quiet([
        "gdbus", "call", "--session",
        "--dest", "org.kde.kglobalaccel",
        "--object-path", "/kglobalaccel",
        "--method", "org.kde.KGlobalAccel.setShortcut",
        action, "[201326664]", "4",
    ])


def _unregister_kde_dbus() -> None:
    if not shutil.which("gdbus"):
        return
    _run_quiet([
        "gdbus", "call", "--session",
        "--dest", "org.kde.kglobalaccel",
        "--object-path", "/kglobalaccel",
        "--method", "org.kde.KGlobalAccel.unregister",
        "hoard.desktop", "Toggle",
    ])


def register_linux_shortcut(exec_cmd: str) -> None:
    """Register Ctrl+Alt+H -> hoard --toggle in KDE Plasma or GNOME when present."""
    kglobal_cfg = _xdg_config_home() / "kglobalshortcutsrc"
    kwrite = _kde_config_tool()
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    if "KDE" in desktop or (kwrite and kglobal_cfg.is_file()):
        if kwrite and kglobal_cfg.is_file():
            _run_quiet([
                kwrite, "--file", str(kglobal_cfg),
                "--group", "services", "--group", "hoard.desktop",
                "--key", "Toggle", "Ctrl+Alt+H",
            ])
        _register_kde_dbus()
        return

    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    if "XFCE" in desktop and shutil.which("xfconf-query"):
        subprocess.run(
            [
                "xfconf-query",
                "-c",
                "xfce4-keyboard-shortcuts",
                "-p",
                "/commands/custom/<Primary><Alt>h",
                "-n",
                "-t",
                "string",
                "-s",
                f"{exec_cmd} --toggle",
            ],
            capture_output=True,
            check=False,
        )
        return

    if ("GNOME" in desktop or "CINNAMON" in desktop) and shutil.which("gsettings"):
        is_cinnamon = "CINNAMON" in desktop
        schema = (
            "org.cinnamon.desktop.keybindings"
            if is_cinnamon
            else "org.gnome.settings-daemon.plugins.media-keys"
        )
        list_key = "custom-list" if is_cinnamon else "custom-keybindings"
        item_id = "hoard" if is_cinnamon else "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/hoard/"
        cur = subprocess.run(
            ["gsettings", "get", schema, list_key],
            capture_output=True,
            text=True,
            check=False,
        )
        if cur.returncode == 0 and item_id not in cur.stdout:
            existing = cur.stdout.strip()
            if existing in ("@as []", "[]", ""):
                new_list = f"['{item_id}']"
            else:
                new_list = existing.rstrip("]") + f", '{item_id}']"
            subprocess.run(
                ["gsettings", "set", schema, list_key, new_list],
                capture_output=True,
                check=False,
            )
        item_schema = (
            f"org.cinnamon.desktop.keybindings.custom-keybinding:/org/cinnamon/desktop/keybindings/custom-keybindings/{item_id}/"
            if is_cinnamon
            else f"{schema}.custom-keybinding:{item_id}"
        )
        binding_val = ["<Primary><Alt>h"] if is_cinnamon else "<Control><Alt>h"
        for key, val in (
            ("name", "Mostrar / Ocultar Hoard"),
            ("command", f"{exec_cmd} --toggle"),
            ("binding", str(binding_val) if is_cinnamon else binding_val),
        ):
            subprocess.run(
                ["gsettings", "set", item_schema, key, val],
                capture_output=True,
                check=False,
            )


def unregister_linux_shortcut() -> None:
    """Remove the Linux desktop global shortcut entry when uninstalling."""
    kglobal_cfg = _xdg_config_home() / "kglobalshortcutsrc"
    kwrite = _kde_config_tool()
    if kwrite and kglobal_cfg.is_file():
        _run_quiet([
            kwrite, "--file", str(kglobal_cfg),
            "--group", "services", "--group", "hoard.desktop",
            "--key", "Toggle", "--delete",
        ])
    _unregister_kde_dbus()

    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    if "XFCE" in desktop and shutil.which("xfconf-query"):
        subprocess.run(
            [
                "xfconf-query",
                "-c",
                "xfce4-keyboard-shortcuts",
                "-p",
                "/commands/custom/<Primary><Alt>h",
                "-r",
            ],
            capture_output=True,
            check=False,
        )
