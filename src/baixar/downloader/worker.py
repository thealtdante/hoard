"""Cross-platform asynchronous yt-dlp download worker thread."""

from __future__ import annotations

import codecs
import shutil
import subprocess
import tempfile
import threading
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from baixar.config import get_logger
from baixar.deps import DepResult
from baixar.deps.paths import subprocess_creation_flags, temp_work_dir
from baixar.downloader.command import build_command
from baixar.downloader.parser import (
    compute_clip_duration,
    count_batch_links,
    detect_batch_item,
    format_batch_summary,
    humanize_ytdlp_error,
    parse_progress_line,
)
from baixar.downloader.postprocess_rescue import rescue_completed_media
from baixar.downloader.types import DownloadProgress, DownloadRequest, DownloadResult


class DownloadWorker(QThread):
    """Runs yt-dlp in a subprocess without blocking the Qt UI thread."""

    progress_changed = Signal(object)
    completed = Signal(object)

    def __init__(
        self,
        request: DownloadRequest,
        deps: dict[str, DepResult],
        cache_dir: Path | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._request = request
        self._deps = dict(deps)
        self._cache_dir = cache_dir
        self._proc: subprocess.Popen[bytes] | None = None
        self._lock = threading.Lock()
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True
        with self._lock:
            proc = self._proc
        if proc is None or proc.poll() is not None:
            return
        try:
            proc.terminate()
        except OSError:
            pass

    def _iter_output_segments(self, stream) -> list[str]:
        """Yield CR- or LF-delimited lines immediately from an unbuffered binary pipe."""
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        buf = ""
        while not self._cancelled:
            chunk = stream.read(512)
            if not chunk:
                break
            buf += decoder.decode(chunk)
            while True:
                idx_r = buf.find("\r")
                idx_n = buf.find("\n")
                if idx_r == -1 and idx_n == -1:
                    break
                if idx_r == -1:
                    cut = idx_n
                elif idx_n == -1:
                    cut = idx_r
                else:
                    cut = min(idx_r, idx_n)
                segment = buf[:cut]
                buf = buf[cut + 1 :]
                if segment.strip():
                    yield segment
        tail = buf + decoder.decode(b"", final=True)
        if tail.strip():
            yield tail

    def run(self) -> None:
        try:
            self._request.output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.completed.emit(
                DownloadResult(
                    success=False,
                    output_dir=self._request.output_dir,
                    error=f"Não foi possível acessar a pasta de destino: {exc}",
                )
            )
            return

        base_cache = temp_work_dir(str(self._cache_dir) if self._cache_dir else "")
        job_temp = Path(tempfile.mkdtemp(prefix="job-", dir=str(base_cache)))
        try:
            self._run_download(job_temp)
        finally:
            shutil.rmtree(job_temp, ignore_errors=True)

    def _run_download(self, job_temp: Path) -> None:
        req = replace(self._request, temp_dir=job_temp)
        argv, env = build_command(req, self._deps)
        clip_duration = compute_clip_duration(
            self._request.advanced.clip_start,
            self._request.advanced.clip_end,
        )
        self.progress_changed.emit(DownloadProgress(percent=0.0, stage="Iniciando download..."))

        try:
            proc = subprocess.Popen(
                argv,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
                env=env,
                creationflags=subprocess_creation_flags(),
            )
        except OSError as exc:
            self.completed.emit(
                DownloadResult(
                    success=False,
                    output_dir=self._request.output_dir,
                    error=f"Falha ao iniciar yt-dlp: {exc}",
                )
            )
            return

        with self._lock:
            self._proc = proc

        current_file = ""
        last_error = ""
        in_thumb_pp = False
        thumb_pp_failed = False
        prep_error_seen = False
        batch_errors: list[str] = []
        last_failed_idx = -1
        batch_total = count_batch_links(self._request.batch_file) if self._request.batch_file else 0
        batch_idx = 0

        assert proc.stdout is not None
        for raw_line in self._iter_output_segments(proc.stdout):
            if self._cancelled:
                break
            line = raw_line.strip()
            if line.startswith("[MoveFiles] Moving file ") and '" to "' in line:
                dest_part = line.rsplit('" to "', 1)[-1].strip().strip('"')
                if dest_part:
                    current_file = Path(dest_part).name
            if "[ThumbnailsConvertor]" in line or "[EmbedThumbnail]" in line:
                in_thumb_pp = True
            elif line.startswith("[") and "]" in line and not line.startswith("[debug]"):
                in_thumb_pp = False
            if "ERROR:" in line:
                err_body = line.split("ERROR:", 1)[1].strip()
                if err_body.startswith("Preprocessing:"):
                    # Non-fatal pre-download thumbnail conversion failure; download continues
                    prep_error_seen = True
                    continue
                last_error = err_body
                if in_thumb_pp or "Error opening output files: Invalid argument" in err_body:
                    thumb_pp_failed = True
                elif self._request.batch_file is not None and last_failed_idx != batch_idx:
                    batch_errors.append(humanize_ytdlp_error(err_body))
                    last_failed_idx = batch_idx

            item_hit = detect_batch_item(line, batch_idx, batch_total)
            if item_hit is not None:
                batch_idx, batch_total = item_hit
                self.progress_changed.emit(
                    DownloadProgress(
                        percent=None,
                        stage=f"[{batch_idx}/{batch_total}] Preparando...",
                        filename=current_file,
                    )
                )
                continue

            prog = parse_progress_line(
                line,
                current_file=current_file,
                clip_duration_sec=clip_duration,
            )
            if prog is not None:
                if prog.filename:
                    current_file = prog.filename
                if batch_total > 1 and batch_idx > 0:
                    prog = DownloadProgress(
                        percent=prog.percent,
                        stage=f"[{batch_idx}/{batch_total}] {prog.stage}",
                        speed=prog.speed,
                        eta=prog.eta,
                        filename=prog.filename,
                    )
                self.progress_changed.emit(prog)

        if self._cancelled:
            try:
                proc.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            with self._lock:
                self._proc = None
            self.completed.emit(
                DownloadResult(
                    success=False,
                    output_dir=self._request.output_dir,
                    cancelled=True,
                )
            )
            return

        code = proc.wait()
        with self._lock:
            self._proc = None
        get_logger().info(
            "Download finished: code=%s mode=%s fmt=%s batch=%s err=%s",
            code,
            self._request.mode,
            self._request.fmt,
            bool(self._request.batch_file),
            last_error[:120],
        )

        if code == 0:
            summary = (
                format_batch_summary(batch_total or batch_idx, batch_errors)
                if self._request.batch_file is not None
                else ""
            )
            self.progress_changed.emit(
                DownloadProgress(percent=100.0, stage="Concluído", filename=current_file)
            )
            self.completed.emit(
                DownloadResult(
                    success=True,
                    output_dir=self._request.output_dir,
                    filename=current_file,
                    summary=summary,
                )
            )
        elif self._request.batch_file is not None:
            ffmpeg_dep = self._deps.get("ffmpeg")
            ffmpeg_path = ffmpeg_dep.path if ffmpeg_dep else None
            if thumb_pp_failed:
                rescue_completed_media(job_temp, self._request.output_dir, ffmpeg_path)
            total_eff = batch_total or batch_idx
            summary = format_batch_summary(total_eff, batch_errors)
            ok_count = max(0, total_eff - len(batch_errors))
            if ok_count > 0 or current_file:
                self.progress_changed.emit(
                    DownloadProgress(percent=100.0, stage="Lote concluído", filename=current_file)
                )
                self.completed.emit(
                    DownloadResult(
                        success=True,
                        output_dir=self._request.output_dir,
                        filename=current_file,
                        summary=summary,
                    )
                )
            else:
                self.completed.emit(
                    DownloadResult(
                        success=False,
                        output_dir=self._request.output_dir,
                        error=summary,
                    )
                )
        elif thumb_pp_failed:
            ffmpeg_dep = self._deps.get("ffmpeg")
            ffmpeg_path = ffmpeg_dep.path if ffmpeg_dep else None
            rescued = rescue_completed_media(job_temp, self._request.output_dir, ffmpeg_path)
            if rescued:
                self.progress_changed.emit(
                    DownloadProgress(percent=100.0, stage="Concluído", filename=rescued)
                )
                self.completed.emit(
                    DownloadResult(
                        success=True,
                        output_dir=self._request.output_dir,
                        filename=rescued,
                    )
                )
                return
            err = last_error or f"yt-dlp encerrou com código {code}."
            self.completed.emit(
                DownloadResult(
                    success=False,
                    output_dir=self._request.output_dir,
                    error=err[:180],
                )
            )
        elif prep_error_seen and not last_error and current_file:
            final_path = self._request.output_dir / current_file
            if final_path.is_file() and final_path.stat().st_size > 0:
                self.progress_changed.emit(
                    DownloadProgress(percent=100.0, stage="Concluído", filename=current_file)
                )
                self.completed.emit(
                    DownloadResult(
                        success=True,
                        output_dir=self._request.output_dir,
                        filename=current_file,
                    )
                )
                return
            err = f"yt-dlp encerrou com código {code}."
            self.completed.emit(
                DownloadResult(success=False, output_dir=self._request.output_dir, error=err)
            )
        else:
            err = last_error or f"yt-dlp encerrou com código {code}."
            self.completed.emit(
                DownloadResult(
                    success=False,
                    output_dir=self._request.output_dir,
                    error=err[:180],
                )
            )
