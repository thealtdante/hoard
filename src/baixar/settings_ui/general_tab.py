"""General settings tab: folders (output & cache), defaults, naming, cookies, tray, OS."""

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
    QVBoxLayout,
    QWidget,
)

from baixar.config import AppConfig
from baixar.deps.paths import temp_work_dir
from baixar.installer import install_native_app, uninstall_native_app
from baixar.settings_ui.presets import (
    AUDIO_QUALITY_PRESETS,
    COOKIES_PRESETS,
    FILENAME_PRESETS,
    VIDEO_QUALITY_PRESETS,
    default_downloads_dir,
)
from baixar.settings_ui.widgets import FolderIconButton, SelectBox, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager


class GeneralSettingsTab(QWidget):
    """Scrollable General preferences pane inside the Settings modal."""

    download_dir_changed = Signal(Path)
    cache_dir_changed = Signal(Path)
    default_mode_changed = Signal(str)
    default_format_changed = Signal(str, str)
    quality_pref_changed = Signal(str)
    audio_quality_pref_changed = Signal(str)
    filename_preset_changed = Signal(str)
    default_cookies_changed = Signal(str)
    turbo_changed = Signal(bool)
    minimize_to_tray_changed = Signal(bool)
    install_aria2_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._download_dir = default_downloads_dir()
        self._cache_dir = temp_work_dir()
        self._aria2_available = False
        self._labels: list[QLabel] = []
        self._sublabels: list[QLabel] = []
        self._dividers: list[QFrame] = []
        self._combos: list[SelectBox] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        body = QWidget(scroll)
        body.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 4)
        layout.setSpacing(14)

        # 1. Salvar em & Pasta de cache
        self._path_edit, folder_btn = self._build_folder_row(
            "Salvar em", self._download_dir, self._pick_folder, self._commit_download_path, body, layout
        )
        self._cache_edit, cache_btn = self._build_folder_row(
            "Pasta de cache (temporários)", self._cache_dir, self._pick_cache_folder, self._commit_cache_path, body, layout
        )
        del folder_btn, cache_btn

        layout.addWidget(self._make_divider())

        # 2. Padrão ao abrir
        layout.addWidget(self._make_label("Padrão ao abrir"))
        fmt_row = QHBoxLayout()
        fmt_row.setSpacing(8)
        self._mode_combo = self._make_combo([("video", "Vídeo"), ("audio", "Áudio")], body)
        self._vfmt_combo = self._make_combo([(f, f) for f in ("MP4", "MKV", "WEBM", "MOV")], body)
        self._afmt_combo = self._make_combo([(f, f) for f in ("MP3", "M4A", "OPUS", "FLAC", "WAV")], body)
        self._mode_combo.currentIndexChanged.connect(
            lambda _i: self.default_mode_changed.emit(str(self._mode_combo.currentData()))
        )
        self._vfmt_combo.currentIndexChanged.connect(
            lambda _i: self.default_format_changed.emit("video", str(self._vfmt_combo.currentData()))
        )
        self._afmt_combo.currentIndexChanged.connect(
            lambda _i: self.default_format_changed.emit("audio", str(self._afmt_combo.currentData()))
        )
        fmt_row.addLayout(self._labeled_col("Modo", self._mode_combo, body), 1)
        fmt_row.addLayout(self._labeled_col("Vídeo", self._vfmt_combo, body), 1)
        fmt_row.addLayout(self._labeled_col("Áudio", self._afmt_combo, body), 1)
        layout.addLayout(fmt_row)

        # 3. Qualidade padrão (Vídeo & Música)
        layout.addWidget(self._make_label("Qualidade padrão"))
        qual_row = QHBoxLayout()
        qual_row.setSpacing(8)
        self._quality_combo = self._make_combo(list(VIDEO_QUALITY_PRESETS), body)
        self._quality_combo.setCurrentIndex(3)
        self._quality_combo.currentIndexChanged.connect(
            lambda _i: self.quality_pref_changed.emit(str(self._quality_combo.currentData()))
        )
        self._audio_qual_combo = self._make_combo(list(AUDIO_QUALITY_PRESETS), body)
        self._audio_qual_combo.setCurrentIndex(1)
        self._audio_qual_combo.currentIndexChanged.connect(
            lambda _i: self.audio_quality_pref_changed.emit(str(self._audio_qual_combo.currentData()))
        )
        qual_row.addLayout(self._labeled_col("Vídeo", self._quality_combo, body), 1)
        qual_row.addLayout(self._labeled_col("Música", self._audio_qual_combo, body), 1)
        layout.addLayout(qual_row)

        layout.addWidget(self._make_divider())

        # 4. Padrão de nome & Cookies padrão
        names_row = QHBoxLayout()
        names_row.setSpacing(8)
        self._name_combo = self._make_combo(list(FILENAME_PRESETS), body)
        self._name_combo.currentIndexChanged.connect(
            lambda _i: self.filename_preset_changed.emit(str(self._name_combo.currentData()))
        )
        self._cookies_combo = self._make_combo(list(COOKIES_PRESETS), body)
        self._cookies_combo.currentIndexChanged.connect(
            lambda _i: self.default_cookies_changed.emit(str(self._cookies_combo.currentData()))
        )
        names_row.addLayout(self._labeled_col("Nome do arquivo", self._name_combo, body), 1)
        names_row.addLayout(self._labeled_col("Cookies padrão", self._cookies_combo, body), 1)
        layout.addLayout(names_row)

        layout.addWidget(self._make_divider())

        # 5. Turbo + Tray toggles
        turbo_row = QHBoxLayout()
        turbo_text = QVBoxLayout()
        turbo_text.setSpacing(2)
        turbo_text.addWidget(self._make_label("Usar modo Turbo quando disponível"))
        self._turbo_desc = QLabel("Acelera downloads com múltiplas conexões via aria2c.", body)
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
        self._turbo_warn_lbl = QLabel("aria2 não instalado. Instale para usar o Modo Turbo.", self._turbo_warn)
        self._turbo_warn_lbl.setWordWrap(True)
        warn_layout.addWidget(self._turbo_warn_lbl, 1)
        self._install_aria_btn = QPushButton("Instalar aria2", self._turbo_warn)
        self._install_aria_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._install_aria_btn.setFixedHeight(24)
        self._install_aria_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._install_aria_btn.clicked.connect(self.install_aria2_requested.emit)
        warn_layout.addWidget(self._install_aria_btn)
        self._turbo_warn.hide()
        layout.addWidget(self._turbo_warn)

        tray_row = QHBoxLayout()
        tray_row.addWidget(self._make_label("Minimizar para a bandeja ao fechar"), 1)
        self._tray_toggle = ToggleSwitch(checked=True, parent=body)
        self._tray_toggle.toggled.connect(self.minimize_to_tray_changed.emit)
        tray_row.addWidget(self._tray_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(tray_row)

        layout.addWidget(self._make_divider())

        # 6. Native desktop registration
        sys_row = QHBoxLayout()
        sys_row.setSpacing(8)
        sys_row.addWidget(self._make_label("Integração com o sistema"), 1)
        self._reg_btn = QPushButton("Registrar app", body)
        self._unreg_btn = QPushButton("Remover", body)
        for btn in (self._reg_btn, self._unreg_btn):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(26)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._reg_btn.clicked.connect(self._on_register_native)
        self._unreg_btn.clicked.connect(self._on_unregister_native)
        sys_row.addWidget(self._reg_btn)
        sys_row.addWidget(self._unreg_btn)
        layout.addLayout(sys_row)

        self._sys_feedback = QLabel("", body)
        self._sys_feedback.hide()
        layout.addWidget(self._sys_feedback)

        layout.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll)

        theme_manager.theme_changed.connect(self.apply_theme)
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
            self._path_edit.setText(str(self._download_dir))
            self._path_edit.setToolTip(str(self._download_dir))
        self._cache_dir = temp_work_dir(cfg.cache_dir)
        self._cache_edit.setText(str(self._cache_dir))
        self._cache_edit.setToolTip(str(self._cache_dir))

        self._set_combo(self._mode_combo, cfg.default_mode)
        self._set_combo(self._vfmt_combo, cfg.default_video_format)
        self._set_combo(self._afmt_combo, cfg.default_audio_format)
        self._set_combo(self._quality_combo, cfg.quality_preference)
        self._set_combo(self._audio_qual_combo, cfg.audio_quality_preference)
        self._set_combo(self._name_combo, cfg.filename_preset)
        self._set_combo(self._cookies_combo, cfg.default_cookies)

        for toggle, val in ((self._turbo_toggle, cfg.turbo_enabled), (self._tray_toggle, cfg.minimize_to_tray)):
            toggle.blockSignals(True)
            toggle.setChecked(val)
            toggle.blockSignals(False)
        self._sync_turbo_warning()

    def set_aria2_available(self, available: bool) -> None:
        self._aria2_available = available
        self._sync_turbo_warning()

    def apply_theme(self, pal: ThemePalette) -> None:
        for lbl in self._labels:
            lbl.setStyleSheet(f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;")
        for sub in self._sublabels:
            sub.setStyleSheet(f"color: {pal.text_subtle}; font-size: 10px; background: transparent;")
        for div in self._dividers:
            div.setStyleSheet(f"background: {pal.divider}; border: none;")
        self._turbo_desc.setStyleSheet(f"color: {pal.text_subtle}; font-size: 11px; background: transparent;")
        self._sys_feedback.setStyleSheet(f"color: {pal.text_muted}; font-size: 11px; background: transparent;")
        edit_style = (
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text}; border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {pal.border_strong}; }}"
        )
        self._path_edit.setStyleSheet(edit_style)
        self._cache_edit.setStyleSheet(edit_style)
        combo_style = (
            f"QComboBox {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 26px 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            "QComboBox::drop-down { border: none; width: 24px; }"
            f"QComboBox QAbstractItemView {{ background: {pal.surface}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; selection-background-color: {pal.surface_hover};"
            f"  selection-color: {pal.text}; outline: none; }}"
        )
        for combo in self._combos:
            combo.setStyleSheet(combo_style)
        btn_style = (
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 11px; }}"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong}; background: {pal.surface_hover}; }}"
        )
        self._reg_btn.setStyleSheet(btn_style)
        self._unreg_btn.setStyleSheet(btn_style)
        self._turbo_warn.setStyleSheet(
            f"QFrame#TurboWarn {{ background: {pal.surface_alt}; border: 1px solid #F5A623; border-radius: 8px; }}"
        )
        self._turbo_warn_lbl.setStyleSheet("color: #F5A623; font-size: 11px; background: transparent;")
        self._install_aria_btn.setStyleSheet(
            "QPushButton { background: #F5A623; color: #000000; border: none;"
            "  border-radius: 6px; padding: 0 10px; font-size: 11px; font-weight: 600; }"
            "QPushButton:hover { background: #FFB73B; }"
        )

    def _build_folder_row(
        self, label_text: str, initial: Path, on_pick, on_commit, parent: QWidget, layout: QVBoxLayout
    ) -> tuple[QLineEdit, FolderIconButton]:
        layout.addWidget(self._make_label(label_text))
        row = QHBoxLayout()
        row.setSpacing(8)
        edit = QLineEdit(str(initial), parent)
        edit.setFixedHeight(32)
        edit.setToolTip(str(initial))
        edit.editingFinished.connect(on_commit)
        row.addWidget(edit, 1)
        btn = FolderIconButton(parent)
        btn.clicked.connect(on_pick)
        row.addWidget(btn)
        layout.addLayout(row)
        return edit, btn

    def _labeled_col(self, sub_text: str, widget: QWidget, parent: QWidget) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(4)
        sub = QLabel(sub_text, parent)
        self._sublabels.append(sub)
        col.addWidget(sub)
        col.addWidget(widget)
        return col

    def _make_combo(self, items: list[tuple[str, str]], parent: QWidget) -> SelectBox:
        combo = SelectBox(parent)
        combo.setFixedHeight(32)
        for code, text in items:
            combo.addItem(text, code)
        self._combos.append(combo)
        return combo

    def _set_combo(self, combo: SelectBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.blockSignals(True)
            combo.setCurrentIndex(idx)
            combo.blockSignals(False)

    def _make_label(self, text: str) -> QLabel:
        lbl = QLabel(text, self)
        self._labels.append(lbl)
        return lbl

    def _make_divider(self) -> QFrame:
        line = QFrame(self)
        line.setFixedHeight(1)
        self._dividers.append(line)
        return line

    def _pick_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Escolher pasta de destino", str(self._download_dir))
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
        chosen = QFileDialog.getExistingDirectory(self, "Escolher pasta de cache", str(self._cache_dir))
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

    def _on_register_native(self) -> None:
        items = install_native_app()
        self._sys_feedback.setText(f"Registrado no sistema ({len(items)} itens)." if items else "Falha ao registrar.")
        self._sys_feedback.show()

    def _on_unregister_native(self) -> None:
        removed = uninstall_native_app()
        self._sys_feedback.setText(f"Removido ({len(removed)} itens)." if removed else "Nenhum registro encontrado.")
        self._sys_feedback.show()
