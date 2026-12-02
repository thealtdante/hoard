"""Preset option tables, style builders, and OS directory helpers for General Settings."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths

from baixar.i18n import tr
from baixar.theme import ThemePalette


def language_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("pt", tr("gen.lang_pt")),
        ("en", tr("gen.lang_en")),
    )


def video_quality_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("best", tr("gen.preset.best")),
        ("2160p", "4K (2160p)"),
        ("1440p", "2K (1440p)"),
        ("1080p", tr("gen.preset.1080p")),
        ("720p", tr("gen.preset.720p")),
        ("480p", tr("gen.preset.480p")),
        ("360p", "360p"),
    )


def audio_quality_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("best", tr("gen.preset.best")),
        ("320k", tr("gen.preset.320k")),
        ("256k", tr("gen.preset.256k")),
        ("192k", tr("gen.preset.192k")),
        ("128k", tr("gen.preset.128k")),
        ("96k", "96 kbps"),
    )


def filename_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("id_quality", tr("gen.fn.id_quality")),
        ("title_only", tr("gen.fn.title_only")),
        ("channel_title", tr("gen.fn.channel_title")),
        ("date_title", tr("gen.fn.date_title")),
    )


def cookies_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("none", tr("adv.cookies_none")),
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


def build_general_styles(pal: ThemePalette) -> dict[str, str]:
    """Return theme QSS strings for GeneralSettingsTab widgets."""
    return {
        "edit": (
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text}; border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {pal.border_strong}; }}"
        ),
        "combo": (
            f"QComboBox {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 26px 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            "QComboBox::drop-down { border: none; width: 24px; }"
            f"QComboBox QAbstractItemView {{ background: {pal.surface}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; selection-background-color: {pal.surface_hover};"
            f"  selection-color: {pal.text}; outline: none; }}"
        ),
        "btn": (
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 11px; }}"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong}; background: {pal.surface_hover}; }}"
            f"QPushButton:disabled {{ color: {pal.text_subtle}; background: {pal.bg}; border-color: {pal.divider}; }}"
        ),
        "warn_frame": f"QFrame#TurboWarn {{ background: {pal.surface_alt}; border: 1px solid #F5A623; border-radius: 8px; }}",
        "warn_btn": (
            "QPushButton { background: #F5A623; color: #000000; border: none;"
            "  border-radius: 6px; padding: 0 10px; font-size: 11px; font-weight: 600; }"
            "QPushButton:hover { background: #FFB73B; }"
        ),
    }
