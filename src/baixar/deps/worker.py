"""Qt worker threads for non-blocking dependency checking and installation."""

from __future__ import annotations

import time

from PySide6.QtCore import QThread, Signal

from baixar.deps.checker import DEPENDENCY_SPECS, check_dependency
from baixar.deps.installer import install_dependency
from baixar.deps.paths import managed_bin_dir
from baixar.deps.types import DepResult, DepStatus


class QuickCheckWorker(QThread):
    """Fast silent health-check used on app startup and Settings -> Dependências."""

    MIN_DURATION_SEC = 0.45
    completed = Signal(dict)

    def __init__(self, min_duration: float | None = None, parent=None) -> None:
        super().__init__(parent)
        self._min_duration = self.MIN_DURATION_SEC if min_duration is None else min_duration

    def run(self) -> None:
        started = time.monotonic()
        bin_dir = managed_bin_dir()
        results: dict[str, DepResult] = {}
        for spec in DEPENDENCY_SPECS:
            if self.isInterruptionRequested():
                return
            results[spec.key] = check_dependency(spec, bin_dir)

        remaining = self._min_duration - (time.monotonic() - started)
        if remaining > 0 and not self.isInterruptionRequested():
            time.sleep(remaining)
        self.completed.emit(results)


class DepCheckWorker(QThread):
    """Checks all dependencies asynchronously and emits live per-item updates."""

    INITIAL_DELAY_SEC = 0.25
    MIN_STEP_SEC = 0.28

    item_updated = Signal(object)
    progress_changed = Signal(int, int)
    completed = Signal(list)

    def run(self) -> None:
        bin_dir = managed_bin_dir()
        total = len(DEPENDENCY_SPECS)
        results: list[DepResult] = []

        time.sleep(self.INITIAL_DELAY_SEC)

        for idx, spec in enumerate(DEPENDENCY_SPECS):
            if self.isInterruptionRequested():
                return

            self.item_updated.emit(
                DepResult(
                    key=spec.key,
                    label=spec.label,
                    status=DepStatus.CHECKING,
                    required=spec.required,
                    detail="verificando...",
                )
            )
            started = time.monotonic()
            result = check_dependency(spec, bin_dir)
            remaining = self.MIN_STEP_SEC - (time.monotonic() - started)
            if remaining > 0:
                time.sleep(remaining)
            results.append(result)
            self.item_updated.emit(result)
            self.progress_changed.emit(idx + 1, total)

        self.completed.emit(results)


class DepInstallWorker(QThread):
    """Installs one or more dependencies with live progress updates."""

    item_updated = Signal(object)
    completed = Signal(list)

    def __init__(self, keys: list[str], parent=None) -> None:
        super().__init__(parent)
        self._keys = list(keys)

    def run(self) -> None:
        spec_map = {s.key: s for s in DEPENDENCY_SPECS}
        bin_dir = managed_bin_dir()
        results: list[DepResult] = []

        for key in self._keys:
            if self.isInterruptionRequested():
                return

            spec = spec_map.get(key)
            if spec is None:
                continue

            self.item_updated.emit(
                DepResult(
                    key=spec.key,
                    label=spec.label,
                    status=DepStatus.INSTALLING,
                    required=spec.required,
                    detail="instalando...",
                    progress=0,
                )
            )

            def _emit_progress(pct: int, _spec=spec) -> None:
                self.item_updated.emit(
                    DepResult(
                        key=_spec.key,
                        label=_spec.label,
                        status=DepStatus.INSTALLING,
                        required=_spec.required,
                        detail=f"instalando {pct}%",
                        progress=pct,
                    )
                )

            try:
                install_dependency(key, on_progress=_emit_progress)
                verified = check_dependency(spec, bin_dir)
            except Exception as exc:  # noqa: BLE001
                verified = DepResult(
                    key=spec.key,
                    label=spec.label,
                    status=DepStatus.ERROR,
                    required=spec.required,
                    detail=str(exc)[:80],
                )

            results.append(verified)
            self.item_updated.emit(verified)

            # Installing ffmpeg also installs ffprobe; re-check ffprobe immediately.
            if key == "ffmpeg" and "ffprobe" in spec_map:
                probe_res = check_dependency(spec_map["ffprobe"], bin_dir)
                results.append(probe_res)
                self.item_updated.emit(probe_res)

        self.completed.emit(results)
