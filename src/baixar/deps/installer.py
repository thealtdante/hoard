"""Cross-platform portable installer for missing Hoard dependencies."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path

from baixar.config import default_ssl_context
from baixar.deps.paths import (
    executable_name,
    make_executable,
    managed_bin_dir,
    platform_target,
    subprocess_creation_flags,
)

ProgressCallback = Callable[[int], None]

_USER_AGENT = "Hoard/0.1 (+https://github.com/hoard-app)"


def _download_file(url: str, dest: Path, on_progress: ProgressCallback | None) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=30, context=default_ssl_context()) as resp, dest.open("wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        chunk_size = 64 * 1024
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            out.write(chunk)
            downloaded += len(chunk)
            if on_progress and total > 0:
                pct = min(99, int((downloaded * 100) / total))
                on_progress(pct)


def _extract_binaries(archive: Path, names: tuple[str, ...], dest_dir: Path) -> None:
    wanted = {executable_name(n).lower(): executable_name(n) for n in names}

    with tempfile.TemporaryDirectory(prefix="hoard-extract-") as tmp:
        tmp_path = Path(tmp)
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive, "r") as zf:
                zf.extractall(tmp_path)
        else:
            with tarfile.open(archive, "r:*") as tf:
                tf.extractall(tmp_path, filter="data")

        found = 0
        for file_path in tmp_path.rglob("*"):
            if not file_path.is_file():
                continue
            key = file_path.name.lower()
            if key in wanted:
                target = dest_dir / wanted[key]
                shutil.copy2(file_path, target)
                make_executable(target)
                found += 1

        if found == 0:
            raise RuntimeError(f"Binário não encontrado no pacote baixado ({archive.name}).")


def _install_yt_dlp(bin_dir: Path, on_progress: ProgressCallback | None) -> None:
    os_name, _ = platform_target()
    asset = {
        "linux": "yt-dlp",
        "darwin": "yt-dlp_macos",
        "windows": "yt-dlp.exe",
    }.get(os_name)
    if not asset:
        raise RuntimeError(f"Plataforma não suportada para yt-dlp: {os_name}")

    url = f"https://github.com/yt-dlp/yt-dlp/releases/latest/download/{asset}"
    target = bin_dir / executable_name("yt-dlp")
    with tempfile.TemporaryDirectory(prefix="hoard-ytdlp-") as tmp:
        tmp_file = Path(tmp) / target.name
        _download_file(url, tmp_file, on_progress)
        shutil.copy2(tmp_file, target)
        make_executable(target)


def _install_deno(bin_dir: Path, on_progress: ProgressCallback | None) -> None:
    os_name, arch = platform_target()
    triple = {
        ("linux", "x86_64"): "x86_64-unknown-linux-gnu",
        ("linux", "arm64"): "aarch64-unknown-linux-gnu",
        ("darwin", "x86_64"): "x86_64-apple-darwin",
        ("darwin", "arm64"): "aarch64-apple-darwin",
        ("windows", "x86_64"): "x86_64-pc-windows-msvc",
        ("windows", "arm64"): "aarch64-pc-windows-msvc",
    }.get((os_name, arch))
    if not triple:
        raise RuntimeError(f"Plataforma não suportada para deno: {os_name}/{arch}")

    url = f"https://github.com/denoland/deno/releases/latest/download/deno-{triple}.zip"
    with tempfile.TemporaryDirectory(prefix="hoard-deno-") as tmp:
        archive = Path(tmp) / "deno.zip"
        _download_file(url, archive, on_progress)
        _extract_binaries(archive, ("deno",), bin_dir)


def _install_ffmpeg_suite(bin_dir: Path, on_progress: ProgressCallback | None) -> None:
    os_name, arch = platform_target()
    url = {
        ("linux", "x86_64"): "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz",
        ("linux", "arm64"): "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linuxarm64-gpl.tar.xz",
        ("windows", "x86_64"): "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
        ("windows", "arm64"): "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-winarm64-gpl.zip",
    }.get((os_name, arch))

    if os_name == "darwin":
        # evermeet provides static macOS builds per binary
        with tempfile.TemporaryDirectory(prefix="hoard-ffmpeg-") as tmp:
            for name in ("ffmpeg", "ffprobe"):
                archive = Path(tmp) / f"{name}.zip"
                _download_file(f"https://evermeet.cx/ffmpeg/getrelease/{name}/zip", archive, on_progress)
                _extract_binaries(archive, (name,), bin_dir)
        return

    if not url:
        raise RuntimeError(f"Plataforma não suportada para ffmpeg: {os_name}/{arch}")

    suffix = ".zip" if url.endswith(".zip") else ".tar.xz"
    with tempfile.TemporaryDirectory(prefix="hoard-ffmpeg-") as tmp:
        archive = Path(tmp) / f"ffmpeg{suffix}"
        _download_file(url, archive, on_progress)
        _extract_binaries(archive, ("ffmpeg", "ffprobe"), bin_dir)


def _install_mutagen(on_progress: ProgressCallback | None) -> None:
    if on_progress:
        on_progress(25)
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", "mutagen"],
        capture_output=True,
        text=True,
        check=False,
        creationflags=subprocess_creation_flags(),
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "falha ao instalar mutagen").strip()
        raise RuntimeError(err.splitlines()[-1][:120])
    if on_progress:
        on_progress(100)


def _install_aria2(bin_dir: Path, on_progress: ProgressCallback | None) -> None:
    os_name, arch = platform_target()
    url = {
        ("linux", "x86_64"): "https://github.com/q3aql/aria2-static-builds/releases/download/v1.37.0/aria2-1.37.0-linux-gnu-64bit-build1.tar.bz2",
        ("linux", "arm64"): "https://github.com/q3aql/aria2-static-builds/releases/download/v1.37.0/aria2-1.37.0-linux-gnu-arm-rbpi-build1.tar.bz2",
        ("darwin", "x86_64"): "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-osx-darwin.tar.bz2",
        ("darwin", "arm64"): "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-osx-darwin.tar.bz2",
        ("windows", "x86_64"): "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip",
        ("windows", "arm64"): "https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip",
    }.get((os_name, arch))
    if not url:
        raise RuntimeError(f"Plataforma não suportada para aria2: {os_name}/{arch}")

    suffix = ".zip" if url.endswith(".zip") else ".tar.bz2"
    with tempfile.TemporaryDirectory(prefix="hoard-aria2-") as tmp:
        archive = Path(tmp) / f"aria2{suffix}"
        _download_file(url, archive, on_progress)
        _extract_binaries(archive, ("aria2c",), bin_dir)


def install_dependency(key: str, on_progress: ProgressCallback | None = None) -> None:
    """Install a supported dependency into Hoard's managed bin dir or venv."""
    bin_dir = managed_bin_dir()
    if key == "yt-dlp":
        _install_yt_dlp(bin_dir, on_progress)
    elif key in ("ffmpeg", "ffprobe"):
        _install_ffmpeg_suite(bin_dir, on_progress)
    elif key == "js_runtime":
        _install_deno(bin_dir, on_progress)
    elif key == "mutagen":
        _install_mutagen(on_progress)
    elif key == "aria2":
        _install_aria2(bin_dir, on_progress)
    else:
        raise RuntimeError(f"Instalação automática indisponível para '{key}' nesta plataforma.")
