"""Downloads settings tab: folders, defaults, quality, naming, cookies, Turbo."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from baixar.config import AppConfig
from baixar.deps.paths import temp_work_dir
from baixar.i18n import i18n, tr
from baixar.settings_ui.general_helpers import (
    apply_general_theme,
    build_folder_row,
    labeled_col,
    make_combo,
    refresh_combo_labels,
    set_combo_value,
)
from baixar.settings_ui.presets import (
    audio_quality_presets,
    cookies_presets,
    default_downloads_dir,
    filename_presets,
    video_quality_presets,
)
from baixar.settings_ui.widgets import ElidedLabel, SelectBox, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager


class DownloadsSettingsTab(QWidget):
    """Scrollable Downloads preferences pane inside the Settings modal."""

    download_dir_changed = Signal(Path)
    cache_dir_changed = Signal(Path)
    default_mode_changed = Signal(str)
    default_format_changed = Signal(str, str)
    quality_pref_changed = Signal(str)
    audio_quality_pref_changed = Signal(str)
    filename_preset_changed = Signal(str)
    default_cookies_changed = Signal(str)
    turbo_changed = Signal(bool)
    install_aria2_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._download_dir = default_downloads_dir()
        self._cache_dir = temp_work_dir()
        self._aria2_available = True
        self._labels: list[QLabel] = []
        self._sublabels: list[QLabel] = []
        self._dividers: list[QFrame] = []
        self._combos: list[SelectBox] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        body = QWidget(scroll)
        body.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        body.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(14)

        self._save_lbl, self._path_edit = self._add_folder_row(
            tr("gen.save_in"), self._download_dir, self._pick_folder, self._commit_download_path, body, layout
        )
        self._cache_lbl, self._cache_edit = self._add_folder_row(
            tr("gen.cache_dir"), self._cache_dir, self._pick_cache_folder, self._commit_cache_path, body, layout
        )

        layout.addWidget(self._make_divider())

        self._open_lbl = self._make_label(tr("gen.default_open"))
        layout.addWidget(self._open_lbl)
        defaults_row = QHBoxLayout()
        defaults_row.setSpacing(8)
        self._mode_combo = self._make_combo([("video", tr("home.video")), ("audio", tr("home.audio"))], body)
        self._vfmt_combo = self._make_combo([(f, f) for f in ("MP4", "MKV", "WEBM", "MOV")], body)
        self._afmt_combo = self._make_combo([(f, f) for f in ("MP3", "M4A", "OPUS", "FLAC", "WAV")], body)
        self._mode_combo.currentIndexChanged.connect(lambda: self.default_mode_changed.emit(str(self._mode_combo.currentData())))
        self._vfmt_combo.currentIndexChanged.connect(lambda: self.default_format_changed.emit("video", str(self._vfmt_combo.currentData())))
        self._afmt_combo.currentIndexChanged.connect(lambda: self.default_format_changed.emit("audio", str(self._afmt_combo.currentData())))
        for combo in (self._mode_combo, self._vfmt_combo, self._afmt_combo):
            defaults_row.addWidget(combo, 1)
        layout.addLayout(defaults_row)

        self._qual_lbl = self._make_label(tr("gen.default_quality"))
        layout.addWidget(self._qual_lbl)
        qual_row = QHBoxLayout()
        qual_row.setSpacing(8)
        self._quality_combo = self._make_combo(video_quality_presets(), body)
        self._audio_qual_combo = self._make_combo(audio_quality_presets(), body)
        self._quality_combo.currentIndexChanged.connect(lambda: self.quality_pref_changed.emit(str(self._quality_combo.currentData())))
        self._audio_qual_combo.currentIndexChanged.connect(lambda: self.audio_quality_pref_changed.emit(str(self._audio_qual_combo.currentData())))
        qual_row.addWidget(self._quality_combo, 1)
        qual_row.addWidget(self._audio_qual_combo, 1)
        layout.addLayout(qual_row)

        layout.addWidget(self._make_divider())

        naming_row = QHBoxLayout()
        naming_row.setSpacing(8)
        self._name_combo = self._make_combo(filename_presets(), body)
        self._cookies_combo = self._make_combo(cookies_presets(), body)
        self._name_combo.currentIndexChanged.connect(lambda: self.filename_preset_changed.emit(str(self._name_combo.currentData())))
        self._cookies_combo.currentIndexChanged.connect(lambda: self.default_cookies_changed.emit(str(self._cookies_combo.currentData())))
        self._fn_sub_lbl, fn_col = self._labeled_col(tr("gen.filename"), self._name_combo, body)
        self._ck_sub_lbl, ck_col = self._labeled_col(tr("gen.default_cookies"), self._cookies_combo, body)
        naming_row.addLayout(fn_col, 1)
        naming_row.addLayout(ck_col, 1)
        layout.addLayout(naming_row)

        layout.addWidget(self._make_divider())

        turbo_row = QHBoxLayout()
        turbo_row.setSpacing(10)
        turbo_text = QVBoxLayout()
        turbo_text.setSpacing(2)
        self._turbo_lbl = self._make_label(tr("gen.turbo"), elided=True)
        turbo_text.addWidget(self._turbo_lbl)
        self._turbo_desc = QLabel(tr("gen.turbo_desc"), body)
        self._turbo_desc.setWordWrap(True)
        turbo_text.addWidget(self._turbo_desc)
        turbo_row.addLayout(turbo_text, 1)
        self._turbo_toggle = ToggleSwitch(checked=True, parent=body)
        self._turbo_toggle.toggled.connect(self._on_turbo_toggled)
        turbo_row.addWidget(self._turbo_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(turbo_row)

        self._turbo_warn = QFrame(body)
        self._turbo_warn.setObjectName("TurboWarn")
        warn_layout = QHBoxLayout(self._turbo_warn)
        warn_layout.setContentsMargins(10, 7, 10, 7)
        warn_layout.setSpacing(8)
        self._turbo_warn_lbl = QLabel(tr("gen.turbo_warn"), self._turbo_warn)
        self._turbo_warn_lbl.setWordWrap(True)
        warn_layout.addWidget(self._turbo_warn_lbl, 1)
        self._install_aria_btn = QPushButton(tr("gen.install_now"), self._turbo_warn)
        self._install_aria_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._install_aria_btn.setFixedHeight(24)
        self._install_aria_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._install_aria_btn.clicked.connect(self.install_aria2_requested.emit)
        warn_layout.addWidget(self._install_aria_btn)
        self._turbo_warn.hide()
        layout.addWidget(self._turbo_warn)

        layout.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    @property
    def download_dir(self) -> Path:
        return self._download_dir

    @property
    def cache_dir(self) -> Path:
        return self._cache_dir

    @property
    def turbo_enabled(self) -> bool:
        return self._turbo_toggle.isChecked()

    def apply_saved(self, cfg: AppConfig) -> None:
        if cfg.download_dir:
            self._download_dir = Path(cfg.download_dir)
            self._sync_path_edit(self._path_edit, self._download_dir)
        self._cache_dir = temp_work_dir(cfg.cache_dir)
        self._sync_path_edit(self._cache_edit, self._cache_dir)

        set_combo_value(self._mode_combo, cfg.default_mode)
        set_combo_value(self._vfmt_combo, cfg.default_video_format)
        set_combo_value(self._afmt_combo, cfg.default_audio_format)
        set_combo_value(self._quality_combo, cfg.quality_preference)
        set_combo_value(self._audio_qual_combo, cfg.audio_quality_preference)
        set_combo_value(self._name_combo, cfg.filename_preset)
        set_combo_value(self._cookies_combo, cfg.default_cookies)

        self._turbo_toggle.blockSignals(True)
        self._turbo_toggle.setChecked(cfg.turbo_enabled)
        self._turbo_toggle.blockSignals(False)
        self._sync_turbo_warning()

    def retranslate_ui(self) -> None:
        self._save_lbl.setText(tr("gen.save_in"))
        self._cache_lbl.setText(tr("gen.cache_dir"))
        self._open_lbl.setText(tr("gen.default_open"))
        self._qual_lbl.setText(tr("gen.default_quality"))
        self._fn_sub_lbl.setText(tr("gen.filename"))
        self._ck_sub_lbl.setText(tr("gen.default_cookies"))
        self._turbo_lbl.setText(tr("gen.turbo"))
        self._turbo_desc.setText(tr("gen.turbo_desc"))
        self._turbo_warn_lbl.setText(tr("gen.turbo_warn"))
        if self._install_aria_btn.isEnabled():
            self._install_aria_btn.setText(tr("gen.install_now"))

        for combo, items in (
            (self._mode_combo, [("video", tr("home.video")), ("audio", tr("home.audio"))]),
            (self._quality_combo, video_quality_presets()),
            (self._audio_qual_combo, audio_quality_presets()),
            (self._name_combo, filename_presets()),
            (self._cookies_combo, cookies_presets()),
        ):
            refresh_combo_labels(combo, items)

    def set_aria2_available(self, available: bool) -> None:
        self._aria2_available = available
        self._sync_turbo_warning()

    def set_aria2_installing(self, busy: bool) -> None:
        self._install_aria_btn.setEnabled(not busy)
        self._install_aria_btn.setText(tr("gen.installing") if busy else tr("gen.install_now"))

    def apply_theme(self, pal: ThemePalette) -> None:
        apply_general_theme(
            pal, self._labels, self._sublabels, self._dividers, self._combos,
            (self._path_edit, self._cache_edit), (), self._turbo_desc, None,
            self._turbo_warn, self._turbo_warn_lbl, self._install_aria_btn,
        )

    def _add_folder_row(self, label_text: str, initial: Path, on_pick, on_commit, parent: QWidget, layout: QVBoxLayout) -> tuple[QLabel, QLineEdit]:
        lbl = self._make_label(label_text)
        edit, _ = build_folder_row(lbl, initial, on_pick, on_commit, parent, layout)
        return lbl, edit

    def _labeled_col(self, sub_text: str, widget: QWidget, parent: QWidget) -> tuple[QLabel, QVBoxLayout]:
        sub = ElidedLabel(sub_text, parent)
        self._sublabels.append(sub)
        return sub, labeled_col(sub, widget)

    def _make_combo(self, items: list[tuple[str, str]] | tuple[tuple[str, str], ...], parent: QWidget) -> SelectBox:
        combo = make_combo(items, parent)
        self._combos.append(combo)
        return combo

    def _make_label(self, text: str, elided: bool = False) -> QLabel:
        lbl = ElidedLabel(text, self) if elided else QLabel(text, self)
        self._labels.append(lbl)
        return lbl

    def _make_divider(self) -> QFrame:
        line = QFrame(self)
        line.setFixedHeight(1)
        self._dividers.append(line)
        return line

    def _pick_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, tr("gen.pick_dest"), str(self._download_dir))
        if chosen:
            self._set_download_dir(Path(chosen))

    def _commit_download_path(self) -> None:
        raw = self._path_edit.text().strip()
        if not raw:
            self._path_edit.setText(str(self._download_dir))
            return
        self._set_download_dir(Path(raw).expanduser())

    def _set_download_dir(self, path: Path) -> None:
        changed = path != self._download_dir
        self._download_dir = path
        self._sync_path_edit(self._path_edit, path)
        if changed:
            self.download_dir_changed.emit(path)

    def _pick_cache_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, tr("gen.pick_cache"), str(self._cache_dir))
        if chosen:
            self._set_cache_dir(chosen)

    def _commit_cache_path(self) -> None:
        raw = self._cache_edit.text().strip()
        self._set_cache_dir(str(Path(raw).expanduser()) if raw else "")

    def _set_cache_dir(self, raw_dir: str) -> None:
        resolved = temp_work_dir(raw_dir)
        changed = resolved != self._cache_dir
        self._cache_dir = resolved
        self._sync_path_edit(self._cache_edit, resolved)
        if changed:
            self.cache_dir_changed.emit(resolved)

    def _sync_path_edit(self, edit: QLineEdit, path: Path) -> None:
        edit.setText(str(path))
        edit.setToolTip(str(path))

    def _on_turbo_toggled(self, checked: bool) -> None:
        self._sync_turbo_warning()
        self.turbo_changed.emit(checked)

    def _sync_turbo_warning(self) -> None:
        self._turbo_warn.setVisible(self._turbo_toggle.isChecked() and not self._aria2_available)
