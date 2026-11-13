"""Interactive dual-handle clip range selector synced with manual time inputs."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.deps import DepResult
from baixar.downloader import DurationProbeWorker
from baixar.downloader.parser import parse_timestamp_sec
from baixar.settings_ui import ToggleSwitch
from baixar.theme import ThemePalette, theme_manager


def format_timestamp(seconds: float) -> str:
    """Format seconds as MM:SS or HH:MM:SS."""
    total = max(0, int(round(seconds)))
    hh, rem = divmod(total, 3600)
    mm, ss = divmod(rem, 60)
    if hh > 0:
        return f"{hh:02d}:{mm:02d}:{ss:02d}"
    return f"{mm:02d}:{ss:02d}"


class _RangeSlider(QWidget):
    """OS-agnostic dual-handle horizontal range slider painted with QPainter."""

    range_changed = Signal(int, int)

    HANDLE_RADIUS = 7.0
    PAD_X = 9.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._max_sec = 600
        self._start_sec = 0
        self._end_sec = 600
        self._active_handle: str | None = None
        self._hovered_handle: str | None = None

        self.setFixedHeight(26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        theme_manager.theme_changed.connect(self.update)

    @property
    def max_seconds(self) -> int:
        return self._max_sec

    def set_bounds(self, max_sec: int, start_sec: int, end_sec: int) -> None:
        self._max_sec = max(10, max_sec)
        self._start_sec = max(0, min(self._max_sec - 1, start_sec))
        self._end_sec = max(self._start_sec + 1, min(self._max_sec, end_sec))
        self.update()

    def _track_span(self) -> tuple[float, float]:
        left = self.PAD_X
        right = max(left + 10.0, self.width() - self.PAD_X)
        return left, right

    def _x_for_sec(self, sec: int) -> float:
        left, right = self._track_span()
        ratio = sec / max(1, self._max_sec)
        return left + ratio * (right - left)

    def _sec_for_x(self, x: float) -> int:
        left, right = self._track_span()
        ratio = max(0.0, min(1.0, (x - left) / max(1.0, right - left)))
        return int(round(ratio * self._max_sec))

    def _pick_handle(self, x: float) -> str:
        sx = self._x_for_sec(self._start_sec)
        ex = self._x_for_sec(self._end_sec)
        if abs(x - sx) <= abs(x - ex):
            return "start"
        return "end"

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        x = event.position().x()
        self._active_handle = self._pick_handle(x)
        self._apply_drag(x)
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        x = event.position().x()
        if self._active_handle is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self._apply_drag(x)
            event.accept()
            return
        sx = self._x_for_sec(self._start_sec)
        ex = self._x_for_sec(self._end_sec)
        near_s = abs(x - sx) <= 12.0
        near_e = abs(x - ex) <= 12.0
        hovered = ("start" if abs(x - sx) <= abs(x - ex) else "end") if (near_s or near_e) else None
        if hovered != self._hovered_handle:
            self._hovered_handle = hovered
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._active_handle = None
        super().mouseReleaseEvent(event)

    def _apply_drag(self, x: float) -> None:
        sec = self._sec_for_x(x)
        if self._active_handle == "start":
            new_start = max(0, min(self._end_sec - 1, sec))
            if new_start != self._start_sec:
                self._start_sec = new_start
                self.update()
                self.range_changed.emit(self._start_sec, self._end_sec)
        elif self._active_handle == "end":
            new_end = min(self._max_sec, max(self._start_sec + 1, sec))
            if new_end != self._end_sec:
                self._end_sec = new_end
                self.update()
                self.range_changed.emit(self._start_sec, self._end_sec)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pal = theme_manager.current

        left, right = self._track_span()
        cy = self.height() / 2.0
        sx = self._x_for_sec(self._start_sec)
        ex = self._x_for_sec(self._end_sec)

        # Base track
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(pal.border))
        painter.drawRoundedRect(QRectF(left, cy - 2.0, right - left, 4.0), 2.0, 2.0)

        # Active range track
        painter.setBrush(QColor(pal.accent))
        painter.drawRoundedRect(QRectF(sx, cy - 2.0, max(2.0, ex - sx), 4.0), 2.0, 2.0)

        # Handles
        for name, hx in (("start", sx), ("end", ex)):
            is_hot = self._active_handle == name or self._hovered_handle == name
            r = self.HANDLE_RADIUS + (1.0 if is_hot else 0.0)
            painter.setBrush(QColor(pal.accent_hover if is_hot else pal.accent))
            painter.setPen(QPen(QColor(pal.bg), 2.0))
            painter.drawEllipse(QPointF(hx, cy), r, r)


class ClipPicker(QWidget):
    """Dual-mode clip selector: interactive range slider + manual MM:SS/HH:MM:SS inputs."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._url = ""
        self._deps: dict[str, DepResult] = {}
        self._cookies_source = "none"
        self._cookies_file = ""
        self._probed_urls: dict[str, float] = {}
        self._probe_worker: DurationProbeWorker | None = None
        self._known_duration: float | None = None
        self._syncing = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Header: section title + summary + Detect / Clear actions
        top = QHBoxLayout()
        top.setSpacing(6)
        self._section_lbl = QLabel("RECORTE (CLIP)", self)
        top.addWidget(self._section_lbl)

        self._summary_lbl = QLabel("", self)
        top.addWidget(self._summary_lbl)
        top.addStretch(1)

        self._detect_btn = QPushButton("Detectar duração", self)
        self._detect_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._detect_btn.setFixedHeight(22)
        self._detect_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._detect_btn.clicked.connect(self._probe_now)
        top.addWidget(self._detect_btn)

        self._clear_btn = QPushButton("Limpar", self)
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_btn.setFixedHeight(22)
        self._clear_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._clear_btn.clicked.connect(self.clear_clip)
        self._clear_btn.hide()
        top.addWidget(self._clear_btn)
        layout.addLayout(top)

        # Interactive dual-handle range slider
        self._slider = _RangeSlider(self)
        self._slider.range_changed.connect(self._on_slider_changed)
        layout.addWidget(self._slider)

        # Manual inputs row
        inputs_row = QHBoxLayout()
        inputs_row.setSpacing(8)
        self._start_edit = QLineEdit(self)
        self._start_edit.setPlaceholderText("Início  (ex.: 00:15)")
        self._start_edit.setFixedHeight(32)
        self._start_edit.textEdited.connect(self._on_manual_edited)
        inputs_row.addWidget(self._start_edit, 1)

        self._arrow_lbl = QLabel("→", self)
        inputs_row.addWidget(self._arrow_lbl)

        self._end_edit = QLineEdit(self)
        self._end_edit.setPlaceholderText("Fim  (ex.: 01:40)")
        self._end_edit.setFixedHeight(32)
        self._end_edit.textEdited.connect(self._on_manual_edited)
        inputs_row.addWidget(self._end_edit, 1)
        layout.addLayout(inputs_row)

        # Precise cut toggle
        precise_row = QHBoxLayout()
        self._precise_lbl = QLabel("Corte preciso (reencoda no segundo exato)", self)
        precise_row.addWidget(self._precise_lbl)
        precise_row.addStretch(1)
        self._precise_toggle = ToggleSwitch(checked=True, parent=self)
        precise_row.addWidget(self._precise_toggle)
        layout.addLayout(precise_row)

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    @property
    def clip_start(self) -> str:
        return self._start_edit.text().strip()

    @property
    def clip_end(self) -> str:
        return self._end_edit.text().strip()

    @property
    def clip_precise(self) -> bool:
        return self._precise_toggle.isChecked()

    def set_values(self, start: str, end: str, precise: bool) -> None:
        self._syncing = True
        self._start_edit.setText(start)
        self._end_edit.setText(end)
        self._precise_toggle.setChecked(precise)
        self._syncing = False
        self._sync_slider_from_inputs()

    def clear_clip(self) -> None:
        self._syncing = True
        self._start_edit.clear()
        self._end_edit.clear()
        self._syncing = False
        max_s = int(self._known_duration) if self._known_duration else 600
        self._slider.set_bounds(max_s, 0, max_s)
        self._refresh_summary()

    def set_probe_context(
        self,
        url: str,
        deps: dict[str, DepResult],
        cookies_source: str,
        cookies_file: str,
    ) -> None:
        clean = url.strip()
        self._url = clean
        self._deps = dict(deps)
        self._cookies_source = cookies_source
        self._cookies_file = cookies_file
        self._detect_btn.setVisible(bool(clean))

        if clean and clean in self._probed_urls:
            self._apply_detected_duration(self._probed_urls[clean])
        elif clean:
            self._probe_now()
        else:
            self._known_duration = None
            self._sync_slider_from_inputs()

    def _probe_now(self) -> None:
        if not self._url:
            return
        if self._probe_worker is not None and self._probe_worker.isRunning():
            return
        self._detect_btn.setEnabled(False)
        self._detect_btn.setText("Detectando...")
        self._probe_worker = DurationProbeWorker(
            self._url,
            self._deps,
            cookies_source=self._cookies_source,
            cookies_file=self._cookies_file,
            parent=self,
        )
        self._probe_worker.duration_found.connect(self._on_duration_found)
        self._probe_worker.probe_failed.connect(self._on_probe_failed)
        self._probe_worker.start()

    def _on_duration_found(self, url: str, duration: float) -> None:
        self._probed_urls[url] = duration
        self._detect_btn.setEnabled(True)
        self._detect_btn.setText("Detectar duração")
        if url == self._url:
            self._apply_detected_duration(duration)

    def _on_probe_failed(self, _url: str) -> None:
        self._detect_btn.setEnabled(True)
        self._detect_btn.setText("Detectar duração")

    def _apply_detected_duration(self, duration: float) -> None:
        self._known_duration = duration
        self._sync_slider_from_inputs()

    def _on_slider_changed(self, start_sec: int, end_sec: int) -> None:
        if self._syncing:
            return
        self._syncing = True
        max_s = self._slider.max_seconds
        self._start_edit.setText(format_timestamp(start_sec) if start_sec > 0 else "")
        self._end_edit.setText(format_timestamp(end_sec) if end_sec < max_s else "")
        self._syncing = False
        self._refresh_summary()

    def _on_manual_edited(self) -> None:
        if self._syncing:
            return
        self._sync_slider_from_inputs()

    def _sync_slider_from_inputs(self) -> None:
        s_val = parse_timestamp_sec(self._start_edit.text())
        e_val = parse_timestamp_sec(self._end_edit.text())

        base_max = int(self._known_duration) if self._known_duration else 600
        needed_max = max(base_max, int(e_val or 0), int((s_val or 0) + 60))
        start_s = int(s_val) if s_val is not None else 0
        end_s = int(e_val) if e_val is not None else needed_max

        self._slider.set_bounds(needed_max, start_s, end_s)
        self._refresh_summary()

    def _refresh_summary(self) -> None:
        has_clip = bool(self.clip_start or self.clip_end)
        self._clear_btn.setVisible(has_clip)
        s_val = parse_timestamp_sec(self.clip_start) or 0.0
        e_val = parse_timestamp_sec(self.clip_end)
        if e_val is not None and e_val > s_val:
            self._summary_lbl.setText(f"·  Trecho {format_timestamp(e_val - s_val)}")
        elif self._known_duration:
            self._summary_lbl.setText(f"·  Total {format_timestamp(self._known_duration)}")
        else:
            self._summary_lbl.setText("")

    def apply_theme(self, pal: ThemePalette) -> None:
        self._section_lbl.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; background: transparent;"
        )
        self._summary_lbl.setStyleSheet(
            f"color: {pal.text_muted}; font-size: 11px; background: transparent;"
        )
        self._arrow_lbl.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 12px; background: transparent;"
        )
        self._precise_lbl.setStyleSheet(
            f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;"
        )
        input_style = (
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {pal.border_strong}; }}"
        )
        self._start_edit.setStyleSheet(input_style)
        self._end_edit.setStyleSheet(input_style)
        btn_style = (
            f"QPushButton {{ background: transparent; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 6px; padding: 0 8px; font-size: 10px; }}"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong};"
            f"  background: {pal.surface_hover}; }}"
            f"QPushButton:disabled {{ color: {pal.text_subtle}; }}"
        )
        self._detect_btn.setStyleSheet(btn_style)
        self._clear_btn.setStyleSheet(btn_style)
        self._slider.update()
