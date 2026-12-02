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


def register_linux_shortcut(exec_cmd: str) -> None:
    """Register Ctrl+Alt+H -> hoard --toggle in KDE Plasma or GNOME when present."""
    kglobal_cfg = _xdg_config_home() / "kglobalshortcutsrc"
    kwrite = _kde_config_tool()
    if kwrite and kglobal_cfg.is_file():
        subprocess.run(
            [
                kwrite,
                "--file",
                str(kglobal_cfg),
                "--group",
                "services",
                "--group",
                "hoard.desktop",
                "--key",
                "Toggle",
                "Ctrl+Alt+H",
            ],
            capture_output=True,
            check=False,
        )
        if shutil.which("systemctl"):
            subprocess.run(
                ["systemctl", "--user", "restart", "plasma-kglobalaccel.service"],
                capture_output=True,
                check=False,
            )
        return

    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    if "GNOME" in desktop and shutil.which("gsettings"):
        schema = "org.gnome.settings-daemon.plugins.media-keys"
        base_path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/hoard/"
        cur = subprocess.run(
            ["gsettings", "get", schema, "custom-keybindings"],
            capture_output=True,
            text=True,
            check=False,
        )
        if cur.returncode == 0 and base_path not in cur.stdout:
            existing = cur.stdout.strip()
            if existing in ("@as []", "[]", ""):
                new_list = f"['{base_path}']"
            else:
                new_list = existing.rstrip("]") + f", '{base_path}']"
            subprocess.run(
                ["gsettings", "set", schema, "custom-keybindings", new_list],
                capture_output=True,
                check=False,
            )
        item_schema = f"{schema}.custom-keybinding:{base_path}"
        for key, val in (
            ("name", "Mostrar / Ocultar Hoard"),
            ("command", f"{exec_cmd} --toggle"),
            ("binding", "<Control><Alt>h"),
        ):
            subprocess.run(
                ["gsettings", "set", item_schema, key, val],
                capture_output=True,
                check=False,
            )


def unregister_linux_shortcut() -> None:
    """Remove the KDE Plasma global shortcut entry when uninstalling."""
    kglobal_cfg = _xdg_config_home() / "kglobalshortcutsrc"
    kwrite = _kde_config_tool()
    if kwrite and kglobal_cfg.is_file():
        subprocess.run(
            [
                kwrite,
                "--file",
                str(kglobal_cfg),
                "--group",
                "services",
                "--group",
                "hoard.desktop",
                "--key",
                "Toggle",
                "--delete",
            ],
            capture_output=True,
            check=False,
        )
