"""OS-agnostic persistent application settings stored in QStandardPaths.AppConfigLocation."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from PySide6.QtCore import QStandardPaths


@dataclass
class AppConfig:
    theme: str = "default"
    download_dir: str = ""
    quality_preference: str = "1080p"
    turbo_enabled: bool = True
    setup_done: bool = False


def config_file_path() -> Path:
    """Resolve settings.json inside the OS-appropriate config directory."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
    root = Path(base) if base else (Path.home() / ".hoard")
    root.mkdir(parents=True, exist_ok=True)
    return root / "settings.json"


def load_config() -> AppConfig:
    path = config_file_path()
    if not path.is_file():
        return AppConfig()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppConfig()
        return AppConfig(
            theme=str(raw.get("theme", "default")),
            download_dir=str(raw.get("download_dir", "")),
            quality_preference=str(raw.get("quality_preference", "1080p")),
            turbo_enabled=bool(raw.get("turbo_enabled", True)),
            setup_done=bool(raw.get("setup_done", False)),
        )
    except (OSError, json.JSONDecodeError, ValueError):
        return AppConfig()


def save_config(cfg: AppConfig) -> None:
    path = config_file_path()
    tmp = path.with_suffix(".json.tmp")
    try:
        tmp.write_text(json.dumps(asdict(cfg), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass
