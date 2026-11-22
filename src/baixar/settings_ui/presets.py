"""Preset option tables and OS directory helpers for General Settings."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths

VIDEO_QUALITY_PRESETS: tuple[tuple[str, str], ...] = (
    ("best", "Melhor disponível"),
    ("2160p", "4K (2160p)"),
    ("1440p", "2K (1440p)"),
    ("1080p", "Full HD (1080p)"),
    ("720p", "HD (720p)"),
    ("480p", "SD (480p)"),
    ("360p", "360p"),
)

AUDIO_QUALITY_PRESETS: tuple[tuple[str, str], ...] = (
    ("best", "Melhor disponível"),
    ("320k", "320 kbps"),
    ("256k", "256 kbps"),
    ("192k", "192 kbps"),
    ("128k", "128 kbps"),
    ("96k", "96 kbps"),
)

FILENAME_PRESETS: tuple[tuple[str, str], ...] = (
    ("id_quality", "Título [ID · Qualidade]"),
    ("title_only", "Título apenas"),
    ("channel_title", "Canal - Título"),
    ("date_title", "Data - Título"),
)

COOKIES_PRESETS: tuple[tuple[str, str], ...] = (
    ("none", "Desativado"),
    ("firefox", "Firefox"),
    ("chrome", "Chrome"),
    ("chromium", "Chromium"),
    ("edge", "Edge"),
    ("brave", "Brave"),
    ("safari", "Safari"),
)


def default_downloads_dir() -> Path:
    """Resolve the user's Downloads directory dynamically across all OSes."""
    loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    return Path(loc) if loc else (Path.home() / "Downloads")
