"""Rescue completed media from temp workspace when thumbnail conversion fails (e.g. AVIF)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from baixar.deps.paths import subprocess_creation_flags

_MEDIA_EXTS = frozenset({".mp4", ".mkv", ".mov", ".webm", ".mp3", ".m4a", ".opus", ".flac", ".wav"})
_THUMB_EXTS = frozenset({".avif", ".webp", ".jpg", ".jpeg", ".png"})
_EMBED_PIC_EXTS = frozenset({".mp4", ".mov", ".m4a", ".mp3", ".mkv"})


def _find_completed_media(job_temp: Path) -> list[Path]:
    """Return finalized media files sitting in job_temp, largest first."""
    hits: list[Path] = []
    if not job_temp.is_dir():
        return hits
    for p in job_temp.iterdir():
        if not p.is_file():
            continue
        name = p.name.lower()
        if ".part" in name or name.endswith(".ytdl") or ".temp." in name:
            continue
        if p.suffix.lower() in _MEDIA_EXTS and p.stat().st_size > 0:
            hits.append(p)
    hits.sort(key=lambda f: f.stat().st_size, reverse=True)
    return hits


def _find_sidecar_thumb(media_file: Path) -> Path | None:
    """Locate a matching thumbnail file in the same directory."""
    stem = media_file.stem
    for ext in (".jpg", ".jpeg", ".png", ".avif", ".webp"):
        cand = media_file.with_name(f"{stem}{ext}")
        if cand.is_file() and cand.stat().st_size > 0:
            return cand
    for p in media_file.parent.iterdir():
        if p.is_file() and p.stem == stem and p.suffix.lower() in _THUMB_EXTS and p.stat().st_size > 0:
            return p
    return None


def _try_embed_thumbnail(media_file: Path, thumb_file: Path, ffmpeg_path: Path) -> None:
    """Convert any thumbnail (including AVIF) without `-f image2` and attach it as cover art."""
    if media_file.suffix.lower() not in _EMBED_PIC_EXTS:
        return

    jpg_path = thumb_file
    created_jpg = False
    flags = subprocess_creation_flags()

    if thumb_file.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        jpg_path = media_file.with_name(f"{media_file.stem}.rescue_thumb.jpg")
        res = subprocess.run(
            [str(ffmpeg_path), "-y", "-i", str(thumb_file), "-frames:v", "1", "-update", "1", str(jpg_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            check=False,
        )
        if res.returncode != 0 or not jpg_path.is_file():
            jpg_path.unlink(missing_ok=True)
            return
        created_jpg = True

    out_tmp = media_file.with_name(f"{media_file.stem}.rescue_out{media_file.suffix}")
    try:
        embed_res = subprocess.run(
            [
                str(ffmpeg_path),
                "-y",
                "-i",
                str(media_file),
                "-i",
                str(jpg_path),
                "-map",
                "0",
                "-map",
                "1",
                "-c",
                "copy",
                "-disposition:v:1",
                "attached_pic",
                str(out_tmp),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            check=False,
        )
        if embed_res.returncode == 0 and out_tmp.is_file() and out_tmp.stat().st_size > 0:
            out_tmp.replace(media_file)
    finally:
        out_tmp.unlink(missing_ok=True)
        if created_jpg:
            jpg_path.unlink(missing_ok=True)


def rescue_completed_media(
    job_temp: Path,
    output_dir: Path,
    ffmpeg_path: Path | None = None,
) -> str | None:
    """Move completed media from job_temp to output_dir, embedding thumbnail if possible."""
    media_files = _find_completed_media(job_temp)
    if not media_files:
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    primary_name: str | None = None
    for media_file in media_files:
        if ffmpeg_path is not None:
            thumb = _find_sidecar_thumb(media_file)
            if thumb is not None:
                _try_embed_thumbnail(media_file, thumb, ffmpeg_path)
        dest = output_dir / media_file.name
        shutil.move(str(media_file), str(dest))
        if primary_name is None:
            primary_name = dest.name
    return primary_name
