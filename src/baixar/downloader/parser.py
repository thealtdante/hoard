"""Real-time stdout/stderr progress parser for yt-dlp and aria2c."""

from __future__ import annotations

import re
from pathlib import Path

from baixar.downloader.types import DownloadProgress

_YTDLP_PCT_RE = re.compile(
    r"\[download\]\s+(\d+(?:\.\d+)?)%"
    r"(?:.*?at\s+([^\s]+))?"
    r"(?:.*?ETA\s+([^\s]+))?"
)
_ARIA2_PCT_RE = re.compile(r"\((\d+)%\)")
_ARIA2_DL_RE = re.compile(r"DL:([^\s\]]+)")
_ARIA2_ETA_RE = re.compile(r"ETA:([^\s\]]+)")
_DEST_RE = re.compile(r"\[(?:download|Merger|ExtractAudio)\]\s+(?:Destination:|Merging formats into)\s+\"?(.+?)\"?$")
_ALREADY_RE = re.compile(r"\[download\]\s+(.+?)\s+has already been downloaded")


def parse_progress_line(line: str, current_file: str = "") -> DownloadProgress | None:
    """Parse a single yt-dlp/aria2c output line into a DownloadProgress update."""
    text = line.strip()
    if not text:
        return None

    # Destination / final filename detection
    dest_match = _DEST_RE.search(text)
    if dest_match:
        name = Path(dest_match.group(1).strip().strip('"')).name
        stage = "Finalizando mídia..." if "Merging" in text else "Baixando..."
        return DownloadProgress(percent=None, stage=stage, filename=name)

    already_match = _ALREADY_RE.search(text)
    if already_match:
        name = Path(already_match.group(1).strip().strip('"')).name
        return DownloadProgress(percent=100.0, stage="Já baixado", filename=name)

    # yt-dlp standard progress line
    yt_match = _YTDLP_PCT_RE.search(text)
    if yt_match:
        pct = min(100.0, max(0.0, float(yt_match.group(1))))
        speed = (yt_match.group(2) or "").strip()
        eta = (yt_match.group(3) or "").strip()
        if speed == "Unknown":
            speed = ""
        if eta == "Unknown":
            eta = ""
        return DownloadProgress(
            percent=pct,
            stage="Baixando...",
            speed=speed,
            eta=eta,
            filename=current_file,
        )

    # aria2c turbo progress line
    if text.startswith("[#") and "%" in text:
        aria_match = _ARIA2_PCT_RE.search(text)
        if aria_match:
            pct = min(100.0, max(0.0, float(aria_match.group(1))))
            dl_m = _ARIA2_DL_RE.search(text)
            eta_m = _ARIA2_ETA_RE.search(text)
            speed = dl_m.group(1).strip() if dl_m else ""
            eta = eta_m.group(1).strip() if eta_m else ""
            return DownloadProgress(
                percent=pct,
                stage="Baixando (Turbo)...",
                speed=speed,
                eta=eta,
                filename=current_file,
            )

    # Post-processing stages
    if text.startswith("[ExtractAudio]") or text.startswith("[VideoConvertor]"):
        return DownloadProgress(percent=99.0, stage="Convertendo com ffmpeg...", filename=current_file)
    if text.startswith("[Merger]") or text.startswith("[Fixup"):
        return DownloadProgress(percent=99.0, stage="Combinando vídeo e áudio...", filename=current_file)
    if text.startswith("[Metadata]") or text.startswith("[EmbedThumbnail]"):
        return DownloadProgress(percent=99.0, stage="Embutindo capa e metadados...", filename=current_file)
    if text.startswith("[SponsorBlock]"):
        return DownloadProgress(percent=99.0, stage="Aplicando SponsorBlock...", filename=current_file)

    return None
