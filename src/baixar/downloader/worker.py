"""Cross-platform asynchronous yt-dlp download worker thread."""

from __future__ import annotations

import subprocess
import threading

from PySide6.QtCore import QThread, Signal

from baixar.deps import DepResult
from baixar.deps.paths import subprocess_creation_flags
from baixar.downloader.command import build_command
from baixar.downloader.parser import parse_progress_line
from baixar.downloader.types import DownloadProgress, DownloadRequest, DownloadResult


class DownloadWorker(QThread):
    """Runs yt-dlp in a subprocess without blocking the Qt UI thread."""

    progress_changed = Signal(object)
    completed = Signal(object)

    def __init__(
        self,
        request: DownloadRequest,
        deps: dict[str, DepResult],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._request = request
        self._deps = dict(deps)
        self._proc: subprocess.Popen[str] | None = None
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

        argv, env = build_command(self._request, self._deps)
        self.progress_changed.emit(DownloadProgress(percent=0.0, stage="Iniciando download..."))

        try:
            proc = subprocess.Popen(
                argv,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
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

        assert proc.stdout is not None
        for raw_line in proc.stdout:
            if self._cancelled:
                break
            line = raw_line.strip()
            if not line:
                continue
            if "ERROR:" in line:
                last_error = line.split("ERROR:", 1)[1].strip()

            prog = parse_progress_line(line, current_file=current_file)
            if prog is not None:
                if prog.filename:
                    current_file = prog.filename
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

        if code == 0:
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
        else:
            err = last_error or f"yt-dlp encerrou com código {code}."
            self.completed.emit(
                DownloadResult(
                    success=False,
                    output_dir=self._request.output_dir,
                    error=err[:180],
                )
            )
