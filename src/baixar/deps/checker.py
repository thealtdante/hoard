"""Real cross-platform dependency detection for Hoard."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import re
import subprocess
from pathlib import Path

from baixar.deps.paths import find_binary, managed_bin_dir, subprocess_creation_flags
from baixar.deps.types import DepResult, DepSpec, DepStatus

DEPENDENCY_SPECS: tuple[DepSpec, ...] = (
    DepSpec("yt-dlp", "yt-dlp", required=True, description="Motor de download"),
    DepSpec("ffmpeg", "ffmpeg", required=True, description="Vídeo HD/4K e conversões"),
    DepSpec("ffprobe", "ffprobe", required=True, description="Inspeção de mídia"),
    DepSpec("js_runtime", "JS Runtime", required=False, description="node / deno / qjs / bun"),
    DepSpec("mutagen", "mutagen", required=False, description="Capas e metadados em áudio"),
    DepSpec("aria2", "aria2 (Turbo)", required=False, description="Acelerador multi-conexão"),
)

_JS_RUNTIMES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("deno", ("--version",)),
    ("node", ("--version",)),
    ("bun", ("--version",)),
    ("qjs", ("--help",)),
)

_VERSION_RE = re.compile(r"v?(\d+(?:\.\d+)+)")


def _run_version(binary: Path, args: tuple[str, ...]) -> str:
    try:
        proc = subprocess.run(
            [str(binary), *args],
            capture_output=True,
            text=True,
            timeout=4.0,
            check=False,
            creationflags=subprocess_creation_flags(),
        )
    except (OSError, subprocess.SubprocessError):
        return ""

    output = (proc.stdout or proc.stderr or "").strip()
    if not output:
        return ""

    first_line = output.splitlines()[0].strip()
    match = _VERSION_RE.search(first_line)
    return match.group(1) if match else first_line[:24]


def _check_binary_dep(spec: DepSpec, binary_name: str, args: tuple[str, ...], bin_dir: Path) -> DepResult:
    path, source = find_binary(binary_name, bin_dir)
    if path is None:
        status = DepStatus.MISSING if spec.required else DepStatus.OPTIONAL_MISSING
        detail = "não encontrado" if spec.required else "opcional"
        return DepResult(
            key=spec.key,
            label=spec.label,
            status=status,
            required=spec.required,
            detail=detail,
        )

    version = _run_version(path, args)
    detail = f"{version} · {source}" if version else source
    return DepResult(
        key=spec.key,
        label=spec.label,
        status=DepStatus.OK,
        required=spec.required,
        version=version,
        source=source,
        path=path,
        detail=detail,
    )


def _check_yt_dlp(spec: DepSpec, bin_dir: Path) -> DepResult:
    # Managed binary (e.g. from in-app updates) takes precedence over bundled/system
    managed = _check_binary_dep(spec, "yt-dlp", ("--version",), bin_dir)
    if managed.status == DepStatus.OK and managed.source == "gerenciado":
        return managed

    has_py_ytdlp = importlib.util.find_spec("yt_dlp") is not None
    has_cffi = importlib.util.find_spec("curl_cffi") is not None

    # Prefer Python yt-dlp + curl_cffi when available so browser impersonation works
    if has_py_ytdlp and has_cffi:
        try:
            ver = importlib.metadata.version("yt-dlp")
        except importlib.metadata.PackageNotFoundError:
            ver = "ok"
        return DepResult(
            key=spec.key,
            label=spec.label,
            status=DepStatus.OK,
            required=spec.required,
            version=ver,
            source="python+cffi",
            detail=f"{ver} · python+cffi",
        )

    if managed.status == DepStatus.OK:
        return managed

    if has_py_ytdlp:
        try:
            ver = importlib.metadata.version("yt-dlp")
        except importlib.metadata.PackageNotFoundError:
            ver = "ok"
        return DepResult(
            key=spec.key,
            label=spec.label,
            status=DepStatus.OK,
            required=spec.required,
            version=ver,
            source="python",
            detail=f"{ver} · python",
        )
    return managed


def _check_mutagen(spec: DepSpec) -> DepResult:
    if importlib.util.find_spec("mutagen") is not None:
        try:
            ver = importlib.metadata.version("mutagen")
        except importlib.metadata.PackageNotFoundError:
            ver = "ok"
        return DepResult(
            key=spec.key,
            label=spec.label,
            status=DepStatus.OK,
            required=spec.required,
            version=ver,
            source="python",
            detail=f"{ver} · python",
        )

    return DepResult(
        key=spec.key,
        label=spec.label,
        status=DepStatus.MISSING if spec.required else DepStatus.OPTIONAL_MISSING,
        required=spec.required,
        detail="não encontrado" if spec.required else "opcional",
    )


def _check_js_runtime(spec: DepSpec, bin_dir: Path) -> DepResult:
    for runtime_name, args in _JS_RUNTIMES:
        path, source = find_binary(runtime_name, bin_dir)
        if path is None:
            continue
        version = _run_version(path, args)
        ver_label = f"{runtime_name} {version}" if version else runtime_name
        return DepResult(
            key=spec.key,
            label=spec.label,
            status=DepStatus.OK,
            required=spec.required,
            version=ver_label,
            source=source,
            path=path,
            detail=f"{ver_label} · {source}",
        )

    return DepResult(
        key=spec.key,
        label=spec.label,
        status=DepStatus.MISSING if spec.required else DepStatus.OPTIONAL_MISSING,
        required=spec.required,
        detail="não encontrado" if spec.required else "opcional",
    )


def check_dependency(spec: DepSpec, bin_dir: Path | None = None) -> DepResult:
    """Check a single dependency and return its real system/managed status."""
    target_dir = bin_dir or managed_bin_dir()
    if spec.key == "yt-dlp":
        return _check_yt_dlp(spec, target_dir)
    if spec.key == "ffmpeg":
        return _check_binary_dep(spec, "ffmpeg", ("-version",), target_dir)
    if spec.key == "ffprobe":
        return _check_binary_dep(spec, "ffprobe", ("-version",), target_dir)
    if spec.key == "mutagen":
        return _check_mutagen(spec)
    if spec.key == "js_runtime":
        return _check_js_runtime(spec, target_dir)
    if spec.key == "aria2":
        return _check_binary_dep(spec, "aria2c", ("--version",), target_dir)

    return DepResult(
        key=spec.key,
        label=spec.label,
        status=DepStatus.ERROR,
        required=spec.required,
        detail="dependência desconhecida",
    )
