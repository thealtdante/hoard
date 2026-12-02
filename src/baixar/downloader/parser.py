"""Real-time stdout/stderr progress parser for yt-dlp, aria2c, and ffmpeg."""

from __future__ import annotations

import re
from pathlib import Path

from baixar.downloader.types import DownloadProgress
from baixar.i18n import tr

_YTDLP_PCT_RE = re.compile(
    r"\[download\]\s+(\d+(?:\.\d+)?)%"
    r"(?:.*?at\s+([^\s]+))?"
    r"(?:.*?ETA\s+([^\s]+))?"
)
_ARIA2_PCT_RE = re.compile(r"\((\d+)%\)")
_ARIA2_DL_RE = re.compile(r"DL:([^\s\]]+)")
_ARIA2_ETA_RE = re.compile(r"ETA:([^\s\]]+)")
_FFMPEG_TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")
_FFMPEG_SIZE_RE = re.compile(r"(?:size|Lsize)=\s*([^\s]+)")
_FFMPEG_SPEED_RE = re.compile(r"speed=\s*([^\s]+)")
_DEST_RE = re.compile(
    r"\[(?:download|Merger|ExtractAudio)\]\s+(?:Destination:|Merging formats into)\s+\"?(.+?)\"?$"
)
_ALREADY_RE = re.compile(r"\[download\]\s+(.+?)\s+has already been downloaded")
_ITEM_RE = re.compile(r"\[download\]\s+Downloading item\s+(\d+)\s+of\s+(\d+)")
_EXTRACT_URL_RE = re.compile(r"^\[[^\]]+\]\s+Extracting URL:")


def count_batch_links(path: Path) -> int:
    """Count non-empty, non-comment lines in a .txt batch link file."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return 0
    return sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("#"))


def detect_batch_item(line: str, current_idx: int, total: int) -> tuple[int, int] | None:
    """Detect item progress in playlists or --batch-file downloads."""
    text = line.strip()
    m = _ITEM_RE.search(text)
    if m:
        return int(m.group(1)), int(m.group(2))
    if total > 0 and _EXTRACT_URL_RE.search(text):
        return min(total, current_idx + 1), total
    return None


def parse_timestamp_sec(raw: str) -> float | None:
    """Parse 'SS', 'MM:SS', or 'HH:MM:SS(.ms)' into seconds."""
    text = raw.strip()
    if not text:
        return None
    parts = text.split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return nums[0] * 60.0 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600.0 + nums[1] * 60.0 + nums[2]
    return None


def compute_clip_duration(start_raw: str, end_raw: str) -> float | None:
    """Return expected clip duration in seconds when both bounds are known."""
    end_sec = parse_timestamp_sec(end_raw)
    if end_sec is None:
        return None
    start_sec = parse_timestamp_sec(start_raw) or 0.0
    diff = end_sec - start_sec
    return diff if diff > 0 else None


def parse_progress_line(
    line: str,
    current_file: str = "",
    clip_duration_sec: float | None = None,
) -> DownloadProgress | None:
    """Parse a single yt-dlp/aria2c/ffmpeg output line into DownloadProgress."""
    text = line.strip()
    if not text:
        return None

    # Destination / final filename detection
    dest_match = _DEST_RE.search(text)
    if dest_match:
        name = Path(dest_match.group(1).strip().strip('"')).name
        stage = tr("dl.stage.finalizing") if "Merging" in text else tr("dl.stage.downloading")
        return DownloadProgress(percent=None, stage=stage, filename=name)

    already_match = _ALREADY_RE.search(text)
    if already_match:
        name = Path(already_match.group(1).strip().strip('"')).name
        return DownloadProgress(percent=100.0, stage=tr("dl.stage.already"), filename=name)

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
            stage=tr("dl.stage.downloading"),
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
                stage=tr("dl.stage.turbo"),
                speed=speed,
                eta=eta,
                filename=current_file,
            )

    # ffmpeg live progress (used by --download-sections clips and conversions)
    ff_time = _FFMPEG_TIME_RE.search(text)
    if ff_time:
        hh, mm, ss = int(ff_time.group(1)), int(ff_time.group(2)), float(ff_time.group(3))
        elapsed = hh * 3600.0 + mm * 60.0 + ss
        size_m = _FFMPEG_SIZE_RE.search(text)
        speed_m = _FFMPEG_SPEED_RE.search(text)

        size_str = size_m.group(1) if size_m and size_m.group(1) != "N/A" else ""
        speed_str = speed_m.group(1) if speed_m and speed_m.group(1) != "N/A" else ""

        pct: float | None = None
        if clip_duration_sec and clip_duration_sec > 0:
            pct = min(99.5, max(0.0, (elapsed / clip_duration_sec) * 100.0))

        stage = tr("dl.stage.clipping_size", size=size_str) if size_str else tr("dl.stage.clipping")
        return DownloadProgress(
            percent=pct,
            stage=stage,
            speed=speed_str,
            eta=f"{hh:02d}:{mm:02d}:{int(ss):02d}" if pct is None else "",
            filename=current_file,
        )

    # Extraction / manifest probing stages (so slow sites show live feedback)
    if "Downloading webpage" in text:
        return DownloadProgress(percent=None, stage=tr("dl.stage.info"), filename=current_file)
    if "Downloading m3u8" in text or "Checking hls-" in text or "Downloading API" in text:
        return DownloadProgress(percent=None, stage=tr("dl.stage.stream"), filename=current_file)

    # Post-processing stages
    if text.startswith("[ExtractAudio]") or text.startswith("[VideoConvertor]"):
        return DownloadProgress(percent=99.0, stage=tr("dl.stage.ffmpeg"), filename=current_file)
    if text.startswith("[Merger]") or text.startswith("[Fixup"):
        return DownloadProgress(percent=99.0, stage=tr("dl.stage.merging"), filename=current_file)
    if text.startswith("[Metadata]") or text.startswith("[EmbedThumbnail]"):
        return DownloadProgress(percent=99.0, stage=tr("dl.stage.metadata"), filename=current_file)
    if text.startswith("[SponsorBlock]"):
        return DownloadProgress(percent=99.0, stage=tr("dl.stage.sponsorblock"), filename=current_file)

    return None


_EXTRACTOR_ERR_RE = re.compile(r"^\[([^\]]+)\]\s*(?:[^:]+:\s*)?(.*)$")


def humanize_ytdlp_error(raw: str) -> str:
    """Turn a raw yt-dlp ERROR message into a concise, readable Portuguese summary."""
    msg = raw.strip()
    source = ""
    m = _EXTRACTOR_ERR_RE.match(msg)
    if m:
        source = m.group(1).strip().lower()
        body = m.group(2).strip()
    else:
        body = msg

    low = body.lower()
    if "authentication is required" in low or "sign in" in low or "cookies" in low:
        reason = tr("dl.err.auth")
    elif "403" in low or "forbidden" in low or "tls fingerprint" in low:
        reason = tr("dl.err.403")
    elif "client challenge" in low or "impersonat" in low:
        reason = tr("dl.err.antibot")
    elif "404" in low or "unavailable" in low or "not available" in low:
        reason = tr("dl.err.unavailable")
    elif "timed out" in low or "timeout" in low:
        reason = tr("dl.err.timeout")
    else:
        reason = body[:44] + ("…" if len(body) > 44 else "")

    return f"{source}: {reason}" if source else reason


def format_batch_summary(total: int, errors: list[str]) -> str:
    """Build a human-readable batch summary like '26/30 concluídos · 4 falharam (...)'."""
    failed = len(errors)
    total_eff = max(total, failed)
    ok = max(0, total_eff - failed)
    if failed == 0:
        return tr("dl.batch.ok_only", ok=ok, total=total_eff)
    details = "; ".join(errors[:4])
    if failed > 4:
        details += f"; +{failed - 4}"
    return tr("dl.batch.with_err", ok=ok, total=total_eff, failed=failed, details=details)
