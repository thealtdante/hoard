"""Pure cross-platform yt-dlp command and environment builder."""

from __future__ import annotations

import importlib.util
import os
import shlex
import sys
from pathlib import Path

from baixar.deps import DepResult, DepStatus
from baixar.deps.paths import find_binary, managed_bin_dir
from baixar.downloader.types import DownloadRequest

_VIDEO_SUB_CONTAINERS = frozenset({"mp4", "mkv", "mov"})
_THUMBNAIL_AUDIO_FORMATS = frozenset({"mp3", "m4a", "opus", "flac"})
_THUMBNAIL_VIDEO_FORMATS = frozenset({"mp4", "mkv"})
_KNOWN_JS_RUNTIMES = ("deno", "node", "bun", "qjs")
_BROWSER_IMPERSONATE_MAP = {
    "firefox": "firefox",
    "safari": "safari",
    "edge": "edge",
    "chrome": "chrome",
    "chromium": "chrome",
    "brave": "chrome",
    "opera": "chrome",
    "vivaldi": "chrome",
}


def _yt_dlp_python_cmd() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--yt-dlp-cli"]
    return [sys.executable, "-m", "yt_dlp"]


def _resolve_yt_dlp_base(deps: dict[str, DepResult]) -> list[str]:
    hit = deps.get("yt-dlp")
    if hit and hit.status == DepStatus.OK:
        if hit.path is not None:
            return [str(hit.path)]
        if hit.source.startswith("python"):
            return _yt_dlp_python_cmd()
    path, _ = find_binary("yt-dlp")
    if path is not None:
        return [str(path)]
    return _yt_dlp_python_cmd()


def _build_env(deps: dict[str, DepResult]) -> dict[str, str]:
    env = dict(os.environ)
    extra_dirs: list[str] = [str(managed_bin_dir())]
    for dep in deps.values():
        if dep.path is not None:
            parent = str(dep.path.parent)
            if parent not in extra_dirs:
                extra_dirs.append(parent)
    current_path = env.get("PATH", "")
    env["PATH"] = os.pathsep.join([*extra_dirs, current_path]) if current_path else os.pathsep.join(extra_dirs)
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _format_selector(req: DownloadRequest) -> list[str]:
    fmt = req.fmt.lower()
    quality = req.quality.lower()

    if req.mode == "audio":
        args = ["-x", "--audio-format", fmt]
        if fmt in ("mp3", "m4a", "opus"):
            if quality == "best":
                args += ["--audio-quality", "0"]
            elif quality.endswith("k"):
                args += ["--audio-quality", f"{quality.upper()}"]
        elif fmt in ("flac", "wav"):
            if quality == "16bit":
                args += ["--postprocessor-args", "ExtractAudio:-ar 44100 -sample_fmt s16"]
            elif quality == "24bit":
                args += ["--postprocessor-args", "ExtractAudio:-ar 48000 -sample_fmt s32"]
        return args

    # Video mode
    height_map = {
        "360p": 360,
        "480p": 480,
        "720p": 720,
        "1080p": 1080,
        "1440p": 1440,
        "2160p": 2160,
    }
    max_h = height_map.get(quality)
    fmt_expr = "bv*+ba/b/best"

    if fmt == "mov":
        args = ["-f", fmt_expr, "--merge-output-format", "mp4", "--remux-video", "mov"]
    else:
        args = ["-f", fmt_expr, "--merge-output-format", fmt]

    sort_parts: list[str] = []
    if max_h:
        # `res:N` in yt-dlp matches min(width, height) <= N (works for both 16:9 and 9:16)
        sort_parts.append(f"res:{max_h}")

    preset = req.advanced.codec_preset
    if preset == "compat":
        sort_parts.append("vcodec:h264,acodec:aac,ext:mp4:m4a")
    elif preset == "compact":
        sort_parts.append("vcodec:av01,vcodec:vp9,acodec:opus")
    elif fmt in ("mp4", "mov"):
        sort_parts.append("ext:mp4:m4a")
    elif fmt == "webm":
        sort_parts.append("ext:webm")

    if sort_parts:
        args += ["-S", ",".join(sort_parts)]
    return args


def _has_clip(req: DownloadRequest) -> bool:
    return bool(req.advanced.clip_start.strip() or req.advanced.clip_end.strip())


def _is_available(deps: dict[str, DepResult], key: str) -> bool:
    hit = deps.get(key)
    return hit is not None and hit.status == DepStatus.OK


def _build_output_template(req: DownloadRequest) -> str:
    """Build a collision-free, cross-platform output template per preset, quality, and clip."""
    clip_part = ""
    if _has_clip(req):
        s = (req.advanced.clip_start.strip() or "0").replace(":", "-")
        e = (req.advanced.clip_end.strip() or "fim").replace(":", "-")
        clip_part = f" {s}_{e}"

    preset = req.filename_preset
    if preset == "title_only":
        return f"%(title).120B{clip_part}.%(ext)s"
    if preset == "channel_title":
        return f"%(uploader,channel|Hoard).40B - %(title).90B{clip_part}.%(ext)s"
    if preset == "date_title":
        return f"%(upload_date>%Y-%m-%d|sem-data)s - %(title).90B{clip_part}.%(ext)s"

    parts = [req.quality]
    if clip_part:
        parts.append(clip_part.strip())
    suffix = " ".join(p for p in parts if p)
    return f"%(title).100B [%(id)s {suffix}].%(ext)s"


def _resolve_js_runtime_arg(deps: dict[str, DepResult]) -> list[str]:
    hit = deps.get("js_runtime")
    if hit and hit.status == DepStatus.OK and hit.path is not None:
        stem = hit.path.stem.lower()
        for name in _KNOWN_JS_RUNTIMES:
            if stem == name or stem.startswith(name):
                return ["--js-runtimes", f"{name}:{hit.path}"]
    return []


def build_command(
    req: DownloadRequest,
    deps: dict[str, DepResult],
) -> tuple[list[str], dict[str, str]]:
    """Build OS-agnostic yt-dlp argv and subprocess environment."""
    argv = _resolve_yt_dlp_base(deps)
    concurrent_frags = "12" if req.turbo_enabled else "4"
    argv += [
        "--newline",
        "--progress",
        "--no-color",
        "--windows-filenames",
        "--concurrent-fragments",
        concurrent_frags,
        "--socket-timeout",
        "15",
        "--fragment-retries",
        "10",
        "-P",
        f"home:{req.output_dir}",
        "-o",
        _build_output_template(req),
    ]
    if req.temp_dir is not None:
        argv += ["-P", f"temp:{req.temp_dir}"]

    # Point yt-dlp explicitly to detected ffmpeg and JS runtime when available
    ffmpeg_dep = deps.get("ffmpeg")
    if ffmpeg_dep and ffmpeg_dep.path is not None:
        argv += ["--ffmpeg-location", str(ffmpeg_dep.path.parent)]
    argv += _resolve_js_runtime_arg(deps)

    argv += _format_selector(req)

    adv = req.advanced

    # Cookies & TLS/HTTP impersonation (default to Chrome when curl_cffi is available,
    # or match the selected browser when using --cookies-from-browser)
    impersonate_target = "chrome"
    if adv.cookies_source == "file" and adv.cookies_file.strip():
        argv += ["--cookies", adv.cookies_file.strip()]
    elif adv.cookies_source not in ("", "none", "file"):
        argv += ["--cookies-from-browser", adv.cookies_source]
        impersonate_target = _BROWSER_IMPERSONATE_MAP.get(adv.cookies_source.lower(), "chrome")

    if "--impersonate" not in adv.extra_args and importlib.util.find_spec("curl_cffi") is not None:
        argv += ["--impersonate", impersonate_target]

    # Clip / Section download
    if _has_clip(req):
        start = adv.clip_start.strip() or "0"
        end = adv.clip_end.strip() or "inf"
        argv += ["--download-sections", f"*{start}-{end}"]
        if adv.clip_precise:
            argv.append("--force-keyframes-at-cuts")

    # Subtitles
    if adv.subtitles:
        argv += ["--write-subs", "--write-auto-subs"]
        if adv.subtitles_lang == "auto":
            argv += ["--sub-langs", "all,-live_chat"]
        else:
            lang = adv.subtitles_lang
            argv += ["--sub-langs", f"{lang}.*,{lang}"]
        if adv.embed_subtitles and req.mode == "video" and req.fmt.lower() in _VIDEO_SUB_CONTAINERS:
            argv += ["--embed-subs"]

    # Metadata & Cover thumbnail (skip during --download-sections clips to avoid
    # ffmpeg postprocessing failures on clipped streams/chapters)
    if adv.embed_metadata and not _has_clip(req):
        argv += ["--embed-metadata"]
        fmt_low = req.fmt.lower()
        supports_thumb = (
            fmt_low in _THUMBNAIL_AUDIO_FORMATS
            if req.mode == "audio"
            else fmt_low in _THUMBNAIL_VIDEO_FORMATS
        )
        if supports_thumb:
            argv += ["--embed-thumbnail", "--convert-thumbnails", "jpg"]

    # SponsorBlock
    if adv.sponsorblock:
        argv += ["--sponsorblock-remove", "sponsor,selfpromo,interaction"]

    # Playlist handling
    if adv.playlist_mode == "all":
        argv += ["--yes-playlist"]
        if adv.playlist_items.strip():
            argv += ["--playlist-items", adv.playlist_items.strip()]
    else:
        argv += ["--no-playlist"]

    # Turbo (aria2c) — enabled for HTTP/HTTPS when installed and not clipping
    if req.turbo_enabled and _is_available(deps, "aria2") and not _has_clip(req):
        argv += [
            "--downloader",
            "http,https:aria2c",
            "--downloader-args",
            "aria2c:-x 16 -s 16 -k 1M --file-allocation=none --summary-interval=1",
        ]

    # Network limits & proxy from global settings
    if req.rate_limit.strip():
        argv += ["--limit-rate", req.rate_limit.strip()]
    if req.proxy_url.strip():
        argv += ["--proxy", req.proxy_url.strip()]

    # Power-user extra flags (safe cross-platform split, shell=False)
    if adv.extra_args.strip():
        try:
            argv += shlex.split(adv.extra_args.strip(), posix=(os.name != "nt"))
        except ValueError:
            argv += adv.extra_args.strip().split()

    if req.batch_file is not None:
        argv += ["--ignore-errors", "--batch-file", str(req.batch_file)]
    else:
        argv += ["--force-overwrites", req.url.strip()]
    return argv, _build_env(deps)
