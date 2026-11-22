"""Data models for cross-platform media download requests, options, and progress."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AdvancedOptions:
    """User-friendly representation of advanced yt-dlp download options."""

    cookies_source: str = "none"  # none, firefox, chrome, chromium, edge, brave, safari, file
    cookies_file: str = ""
    clip_start: str = ""
    clip_end: str = ""
    clip_precise: bool = True
    subtitles: bool = False
    subtitles_lang: str = "pt"  # pt, en, auto
    embed_subtitles: bool = True
    embed_metadata: bool = True
    sponsorblock: bool = False
    playlist_mode: str = "single"  # single, all
    playlist_items: str = ""
    codec_preset: str = "auto"  # auto, compat, compact
    extra_args: str = ""

    def active_tags(self) -> list[tuple[str, str]]:
        """Return (key, human_label) pills for every non-default active setting."""
        tags: list[tuple[str, str]] = []

        if self.cookies_source != "none":
            if self.cookies_source == "file":
                tags.append(("cookies", "Cookies: arquivo"))
            else:
                tags.append(("cookies", f"Cookies: {self.cookies_source.capitalize()}"))

        if self.clip_start.strip() or self.clip_end.strip():
            start = self.clip_start.strip() or "00:00"
            end = self.clip_end.strip() or "fim"
            tags.append(("clip", f"Recorte {start}–{end}"))

        if self.subtitles:
            lang = self.subtitles_lang.upper()
            tags.append(("subtitles", f"Legendas {lang}"))

        if not self.embed_metadata:
            tags.append(("metadata", "Sem metadados"))

        if self.sponsorblock:
            tags.append(("sponsorblock", "SponsorBlock"))

        if self.playlist_mode == "all":
            items = self.playlist_items.strip()
            label = f"Playlist ({items})" if items else "Playlist inteira"
            tags.append(("playlist", label))

        if self.codec_preset == "compat":
            tags.append(("codec", "H.264 / AAC"))
        elif self.codec_preset == "compact":
            tags.append(("codec", "AV1 / VP9"))

        if self.extra_args.strip():
            tags.append(("extra_args", "Flags extras"))

        return tags

    def clear_tag(self, key: str) -> None:
        """Reset a single setting group back to its default value."""
        if key == "cookies":
            self.cookies_source = "none"
            self.cookies_file = ""
        elif key == "clip":
            self.clip_start = ""
            self.clip_end = ""
            self.clip_precise = True
        elif key == "subtitles":
            self.subtitles = False
        elif key == "metadata":
            self.embed_metadata = True
        elif key == "sponsorblock":
            self.sponsorblock = False
        elif key == "playlist":
            self.playlist_mode = "single"
            self.playlist_items = ""
        elif key == "codec":
            self.codec_preset = "auto"
        elif key == "extra_args":
            self.extra_args = ""


@dataclass(frozen=True)
class DownloadRequest:
    url: str
    mode: str  # "video" | "audio"
    fmt: str  # "MP4", "MKV", "WEBM", "MOV", "MP3", "M4A", "OPUS", "FLAC", "WAV"
    quality: str  # "360p".."2160p", "96k".."320k", "16bit", "24bit", "best"
    output_dir: Path
    turbo_enabled: bool = True
    advanced: AdvancedOptions = field(default_factory=AdvancedOptions)
    batch_file: Path | None = None
    filename_preset: str = "id_quality"  # id_quality | title_only | channel_title | date_title
    rate_limit: str = ""
    proxy_url: str = ""
    temp_dir: Path | None = None


@dataclass(frozen=True)
class DownloadProgress:
    percent: float | None = None  # 0.0 .. 100.0
    stage: str = "Preparando..."
    speed: str = ""
    eta: str = ""
    filename: str = ""


@dataclass(frozen=True)
class DownloadResult:
    success: bool
    output_dir: Path
    filename: str = ""
    error: str = ""
    cancelled: bool = False
    summary: str = ""
