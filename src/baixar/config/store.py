"""OS-agnostic persistent application settings stored in QStandardPaths.AppConfigLocation."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from PySide6.QtCore import QStandardPaths


@dataclass
class AppConfig:
    theme: str = "default"
    language: str = "pt"
    download_dir: str = ""
    cache_dir: str = ""
    default_mode: str = "video"
    default_video_format: str = "MP4"
    default_audio_format: str = "MP3"
    quality_preference: str = "1080p"
    audio_quality_preference: str = "320k"
    filename_preset: str = "id_quality"
    default_cookies: str = "none"
    turbo_enabled: bool = True
    minimize_to_tray: bool = True
    rate_limit: str = ""
    proxy_url: str = ""
    auto_update: bool = True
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
            language=str(raw.get("language", "pt")),
            download_dir=str(raw.get("download_dir", "")),
            cache_dir=str(raw.get("cache_dir", "")),
            default_mode=str(raw.get("default_mode", "video")),
            default_video_format=str(raw.get("default_video_format", "MP4")),
            default_audio_format=str(raw.get("default_audio_format", "MP3")),
            quality_preference=str(raw.get("quality_preference", "1080p")),
            audio_quality_preference=str(raw.get("audio_quality_preference", "320k")),
            filename_preset=str(raw.get("filename_preset", "id_quality")),
            default_cookies=str(raw.get("default_cookies", "none")),
            turbo_enabled=bool(raw.get("turbo_enabled", True)),
            minimize_to_tray=bool(raw.get("minimize_to_tray", True)),
            rate_limit=str(raw.get("rate_limit", "")),
            proxy_url=str(raw.get("proxy_url", "")),
            auto_update=bool(raw.get("auto_update", True)),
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
