"""Interactive dual-handle clip range selector synced with manual time inputs."""

from __future__ import annotations

from PySide6.QtCore import Qt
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
from baixar.home_ui.range_slider import RangeSlider, format_timestamp
from baixar.i18n import i18n, tr
from baixar.settings_ui import ToggleSwitch
from baixar.theme import ThemePalette, theme_manager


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
        self._section_lbl = QLabel(tr("adv.clip_sec"), self)
        top.addWidget(self._section_lbl)

        self._summary_lbl = QLabel("", self)
        top.addWidget(self._summary_lbl)
        top.addStretch(1)

        self._detect_btn = QPushButton(tr("adv.detect_dur"), self)
        self._detect_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._detect_btn.setFixedHeight(22)
        self._detect_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._detect_btn.clicked.connect(self._probe_now)
        top.addWidget(self._detect_btn)

        self._clear_btn = QPushButton(tr("home.clear"), self)
        self._clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear_btn.setFixedHeight(22)
        self._clear_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._clear_btn.clicked.connect(self.clear_clip)
        self._clear_btn.hide()
        top.addWidget(self._clear_btn)
        layout.addLayout(top)

        # Interactive dual-handle range slider
        self._slider = RangeSlider(self)
        self._slider.range_changed.connect(self._on_slider_changed)
        layout.addWidget(self._slider)

        # Manual inputs row
        inputs_row = QHBoxLayout()
        inputs_row.setSpacing(8)
        self._start_edit = QLineEdit(self)
        self._start_edit.setPlaceholderText(tr("adv.start_ph"))
        self._start_edit.setFixedHeight(32)
        self._start_edit.textEdited.connect(self._on_manual_edited)
        inputs_row.addWidget(self._start_edit, 1)

        self._arrow_lbl = QLabel("→", self)
        inputs_row.addWidget(self._arrow_lbl)

        self._end_edit = QLineEdit(self)
        self._end_edit.setPlaceholderText(tr("adv.end_ph"))
        self._end_edit.setFixedHeight(32)
        self._end_edit.textEdited.connect(self._on_manual_edited)
        inputs_row.addWidget(self._end_edit, 1)
        layout.addLayout(inputs_row)

        # Precise cut toggle
        precise_row = QHBoxLayout()
        self._precise_lbl = QLabel(tr("adv.clip_precise"), self)
        precise_row.addWidget(self._precise_lbl)
        precise_row.addStretch(1)
        self._precise_toggle = ToggleSwitch(checked=True, parent=self)
        precise_row.addWidget(self._precise_toggle)
        layout.addLayout(precise_row)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._section_lbl.setText(tr("adv.clip_sec"))
        self._detect_btn.setText(
            tr("adv.detect_dur") if self._detect_btn.isEnabled() else tr("adv.detecting")
        )
        self._clear_btn.setText(tr("home.clear"))
        self._start_edit.setPlaceholderText(tr("adv.start_ph"))
        self._end_edit.setPlaceholderText(tr("adv.end_ph"))
        self._precise_lbl.setText(tr("adv.clip_precise"))
        self._refresh_summary()

    def _is_full_span(self) -> bool:
        if not self._known_duration:
            return False
        s_raw = self._start_edit.text().strip()
        e_raw = self._end_edit.text().strip()
        s_val = parse_timestamp_sec(s_raw) if s_raw else 0.0
        e_val = parse_timestamp_sec(e_raw) if e_raw else self._known_duration
        if s_val is None or e_val is None:
            return False
        return int(s_val) == 0 and int(e_val) >= int(self._known_duration)

    @property
    def clip_start(self) -> str:
        return "" if self._is_full_span() else self._start_edit.text().strip()

    @property
    def clip_end(self) -> str:
        return "" if self._is_full_span() else self._end_edit.text().strip()

    @property
    def clip_precise(self) -> bool:
        return self._precise_toggle.isChecked()

    def set_values(self, start: str, end: str, precise: bool) -> None:
        self._syncing = True
        if not start and not end and self._known_duration:
            self._start_edit.setText("00:00")
            self._end_edit.setText(format_timestamp(self._known_duration))
        else:
            self._start_edit.setText(start)
            self._end_edit.setText(end)
        self._precise_toggle.setChecked(precise)
        self._syncing = False
        self._sync_slider_from_inputs()

    def clear_clip(self) -> None:
        self._syncing = True
        if self._known_duration:
            self._start_edit.setText("00:00")
            self._end_edit.setText(format_timestamp(self._known_duration))
        else:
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
        self._detect_btn.setText(tr("adv.detecting"))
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
        self._detect_btn.setText(tr("adv.detect_dur"))
        if url == self._url:
            self._apply_detected_duration(duration)

    def _on_probe_failed(self, _url: str) -> None:
        self._detect_btn.setEnabled(True)
        self._detect_btn.setText(tr("adv.detect_dur"))

    def _apply_detected_duration(self, duration: float) -> None:
        self._known_duration = duration
        if not self._start_edit.text().strip() and not self._end_edit.text().strip():
            self._syncing = True
            self._start_edit.setText("00:00")
            self._end_edit.setText(format_timestamp(duration))
            self._syncing = False
        self._sync_slider_from_inputs()

    def _on_slider_changed(self, start_sec: int, end_sec: int) -> None:
        if self._syncing:
            return
        self._syncing = True
        max_s = self._slider.max_seconds
        has_dur = self._known_duration is not None
        self._start_edit.setText(format_timestamp(start_sec) if (start_sec > 0 or has_dur) else "")
        self._end_edit.setText(format_timestamp(end_sec) if (end_sec < max_s or has_dur) else "")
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
        if not has_clip and self._known_duration:
            self._summary_lbl.setText(tr("adv.clip_total", duration=format_timestamp(self._known_duration)))
            return
        s_val = parse_timestamp_sec(self.clip_start) or 0.0
        e_val = parse_timestamp_sec(self.clip_end)
        if e_val is not None and e_val > s_val:
            self._summary_lbl.setText(tr("adv.clip_range", duration=format_timestamp(e_val - s_val)))
        elif self._known_duration:
            self._summary_lbl.setText(tr("adv.clip_total", duration=format_timestamp(self._known_duration)))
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
