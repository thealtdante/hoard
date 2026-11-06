"""Form sections for yt-dlp Advanced Mode (cookies, clip, subtitles, playlist, codec)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.settings_ui import FolderIconButton, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager

_COOKIES_OPTIONS: tuple[tuple[str, str], ...] = (
    ("none", "Desativado"),
    ("firefox", "Firefox"),
    ("chrome", "Chrome"),
    ("chromium", "Chromium"),
    ("edge", "Edge"),
    ("brave", "Brave"),
    ("safari", "Safari"),
    ("file", "Arquivo cookies.txt"),
)

_SUB_LANGS: tuple[tuple[str, str], ...] = (
    ("pt", "Português (PT)"),
    ("en", "Inglês (EN)"),
    ("auto", "Automático"),
)

_CODEC_PRESETS: tuple[tuple[str, str], ...] = (
    ("auto", "Automático (recomendado)"),
    ("compat", "Compatível (H.264 / AAC — WhatsApp, iOS, TV)"),
    ("compact", "Compacto (AV1 / VP9 — menor tamanho)"),
)

_INPUT_STYLE = (
    "QLineEdit {"
    "  background: #0F0F0F; color: #E8E8E8; border: 1px solid #222222;"
    "  border-radius: 7px; padding: 0 10px; font-size: 12px;"
    "}"
    "QLineEdit:focus { border-color: #3E3E3E; }"
    "QLineEdit:disabled { color: #4A4A4A; background: #0A0A0A; border-color: #161616; }"
)

_COMBO_STYLE = (
    "QComboBox {"
    "  background: #0F0F0F; color: #E5E5E5; border: 1px solid #222222;"
    "  border-radius: 7px; padding: 0 10px; font-size: 12px;"
    "}"
    "QComboBox:hover { border-color: #363636; }"
    "QComboBox::drop-down { border: none; width: 22px; }"
    "QComboBox QAbstractItemView {"
    "  background: #111111; color: #E5E5E5; border: 1px solid #262626;"
    "  selection-background-color: #242424; selection-color: #FFFFFF; outline: none;"
    "}"
)


class AdvancedForm(QWidget):
    """Scrollable body containing all 6 human-friendly yt-dlp option groups."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")

        self._section_labels: list[QLabel] = []
        self._row_labels: list[QLabel] = []
        self._dividers: list[QFrame] = []

        self._form = QVBoxLayout(self)
        self._form.setContentsMargins(0, 4, 6, 4)
        self._form.setSpacing(14)

        self._build_cookies_section()
        self._form.addWidget(self._divider())
        self._build_clip_section()
        self._form.addWidget(self._divider())
        self._build_extras_section()
        self._form.addWidget(self._divider())
        self._build_playlist_section()
        self._form.addWidget(self._divider())
        self._build_codec_section()
        self._form.addWidget(self._divider())
        self._build_power_section()

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    def apply_theme(self, pal: ThemePalette) -> None:
        input_style = (
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {pal.border_strong}; }}"
            f"QLineEdit:disabled {{ color: {pal.text_subtle}; background: {pal.surface}; border-color: {pal.divider}; }}"
        )
        combo_style = (
            f"QComboBox {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            "QComboBox::drop-down { border: none; width: 22px; }"
            f"QComboBox QAbstractItemView {{ background: {pal.surface}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; selection-background-color: {pal.surface_hover};"
            f"  selection-color: {pal.text}; outline: none; }}"
        )
        for lbl in self._section_labels:
            lbl.setStyleSheet(
                f"color: {pal.text_subtle}; font-size: 10px; font-weight: 600;"
                " letter-spacing: 1.0px; background: transparent;"
            )
        for lbl in self._row_labels:
            lbl.setStyleSheet(
                f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;"
            )
        for div in self._dividers:
            div.setStyleSheet(f"background: {pal.divider}; border: none;")
        for edit in (self._cookie_file_edit, self._clip_start, self._clip_end, self._playlist_items, self._extra_args):
            edit.setStyleSheet(input_style)
        for combo in (self._cookies_combo, self._sub_lang_combo, self._playlist_combo, self._codec_combo):
            combo.setStyleSheet(combo_style)

    def _section_label(self, text: str) -> QLabel:
        lbl = QLabel(text, self)
        self._section_labels.append(lbl)
        return lbl

    def _row_label(self, text: str) -> QLabel:
        lbl = QLabel(text, self)
        self._row_labels.append(lbl)
        return lbl

    def _divider(self) -> QFrame:
        line = QFrame(self)
        line.setFixedHeight(1)
        self._dividers.append(line)
        return line

    def _build_cookies_section(self) -> None:
        self._form.addWidget(self._section_label("ACESSO (COOKIES DO NAVEGADOR)"))
        self._cookies_combo = QComboBox(self)
        self._cookies_combo.setFixedHeight(32)
        self._cookies_combo.setStyleSheet(_COMBO_STYLE)
        for code, text in _COOKIES_OPTIONS:
            self._cookies_combo.addItem(text, code)
        self._cookies_combo.currentIndexChanged.connect(self._toggle_cookie_file_row)
        self._form.addWidget(self._cookies_combo)

        self._cookie_file_row = QWidget(self)
        file_layout = QHBoxLayout(self._cookie_file_row)
        file_layout.setContentsMargins(0, 0, 0, 0)
        file_layout.setSpacing(8)
        self._cookie_file_edit = QLineEdit(self._cookie_file_row)
        self._cookie_file_edit.setReadOnly(True)
        self._cookie_file_edit.setPlaceholderText("Selecionar arquivo cookies.txt...")
        self._cookie_file_edit.setFixedHeight(32)
        self._cookie_file_edit.setStyleSheet(_INPUT_STYLE)
        file_layout.addWidget(self._cookie_file_edit, 1)

        pick_btn = FolderIconButton(self._cookie_file_row)
        pick_btn.setToolTip("Escolher arquivo cookies.txt")
        pick_btn.clicked.connect(self._pick_cookie_file)
        file_layout.addWidget(pick_btn)
        self._form.addWidget(self._cookie_file_row)

    def _build_clip_section(self) -> None:
        self._form.addWidget(self._section_label("RECORTE (CLIP)"))
        row = QHBoxLayout()
        row.setSpacing(8)
        self._clip_start = QLineEdit(self)
        self._clip_start.setPlaceholderText("Início  (ex.: 00:15)")
        self._clip_start.setFixedHeight(32)
        self._clip_start.setStyleSheet(_INPUT_STYLE)
        row.addWidget(self._clip_start, 1)

        arrow = QLabel("→", self)
        arrow.setStyleSheet("color: #5C5C5C; font-size: 12px; background: transparent;")
        row.addWidget(arrow)

        self._clip_end = QLineEdit(self)
        self._clip_end.setPlaceholderText("Fim  (ex.: 01:40)")
        self._clip_end.setFixedHeight(32)
        self._clip_end.setStyleSheet(_INPUT_STYLE)
        row.addWidget(self._clip_end, 1)
        self._form.addLayout(row)

    def _build_extras_section(self) -> None:
        self._form.addWidget(self._section_label("LEGENDAS & EXTRAS"))

        sub_row = QHBoxLayout()
        sub_row.addWidget(self._row_label("Baixar legendas"))
        sub_row.addStretch(1)
        self._sub_lang_combo = QComboBox(self)
        self._sub_lang_combo.setFixedHeight(28)
        self._sub_lang_combo.setStyleSheet(_COMBO_STYLE)
        for code, text in _SUB_LANGS:
            self._sub_lang_combo.addItem(text, code)
        sub_row.addWidget(self._sub_lang_combo)
        self._sub_toggle = ToggleSwitch(checked=False, parent=self)
        self._sub_toggle.toggled.connect(self._sub_lang_combo.setEnabled)
        sub_row.addWidget(self._sub_toggle)
        self._form.addLayout(sub_row)

        meta_row = QHBoxLayout()
        meta_row.addWidget(self._row_label("Embutir capa e metadados"))
        meta_row.addStretch(1)
        self._meta_toggle = ToggleSwitch(checked=True, parent=self)
        meta_row.addWidget(self._meta_toggle)
        self._form.addLayout(meta_row)

        sb_row = QHBoxLayout()
        sb_row.addWidget(self._row_label("SponsorBlock (pular anúncios no YouTube)"))
        sb_row.addStretch(1)
        self._sb_toggle = ToggleSwitch(checked=False, parent=self)
        sb_row.addWidget(self._sb_toggle)
        self._form.addLayout(sb_row)

    def _build_playlist_section(self) -> None:
        self._form.addWidget(self._section_label("PLAYLIST"))
        row = QHBoxLayout()
        row.setSpacing(8)
        self._playlist_combo = QComboBox(self)
        self._playlist_combo.setFixedHeight(32)
        self._playlist_combo.setStyleSheet(_COMBO_STYLE)
        self._playlist_combo.addItem("Apenas este vídeo", "single")
        self._playlist_combo.addItem("Playlist inteira", "all")
        self._playlist_combo.currentIndexChanged.connect(self._toggle_playlist_items)
        row.addWidget(self._playlist_combo, 1)

        self._playlist_items = QLineEdit(self)
        self._playlist_items.setPlaceholderText("Itens (ex.: 1-5, 8)")
        self._playlist_items.setFixedHeight(32)
        self._playlist_items.setStyleSheet(_INPUT_STYLE)
        row.addWidget(self._playlist_items, 1)
        self._form.addLayout(row)

    def _build_codec_section(self) -> None:
        self._form.addWidget(self._section_label("COMPATIBILIDADE / CODEC"))
        self._codec_combo = QComboBox(self)
        self._codec_combo.setFixedHeight(32)
        self._codec_combo.setStyleSheet(_COMBO_STYLE)
        for code, text in _CODEC_PRESETS:
            self._codec_combo.addItem(text, code)
        self._form.addWidget(self._codec_combo)

    def _build_power_section(self) -> None:
        self._form.addWidget(self._section_label("ARGUMENTOS EXTRAS (POWER USER)"))
        self._extra_args = QLineEdit(self)
        self._extra_args.setPlaceholderText("ex.: --limit-rate 5M --proxy http://127.0.0.1:8080")
        self._extra_args.setFixedHeight(32)
        self._extra_args.setStyleSheet(_INPUT_STYLE)
        self._form.addWidget(self._extra_args)

    def _toggle_cookie_file_row(self) -> None:
        self._cookie_file_row.setVisible(self._cookies_combo.currentData() == "file")

    def _toggle_playlist_items(self) -> None:
        self._playlist_items.setEnabled(self._playlist_combo.currentData() == "all")

    def _pick_cookie_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Escolher arquivo cookies.txt", "", "Cookies (*.txt);;Todos (*)"
        )
        if path:
            self._cookie_file_edit.setText(path)

    def _set_combo(self, combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def load_options(self, opts: AdvancedOptions) -> None:
        self._set_combo(self._cookies_combo, opts.cookies_source)
        self._cookie_file_edit.setText(opts.cookies_file)
        self._toggle_cookie_file_row()
        self._clip_start.setText(opts.clip_start)
        self._clip_end.setText(opts.clip_end)
        self._sub_toggle.setChecked(opts.subtitles)
        self._set_combo(self._sub_lang_combo, opts.subtitles_lang)
        self._sub_lang_combo.setEnabled(opts.subtitles)
        self._meta_toggle.setChecked(opts.embed_metadata)
        self._sb_toggle.setChecked(opts.sponsorblock)
        self._set_combo(self._playlist_combo, opts.playlist_mode)
        self._playlist_items.setText(opts.playlist_items)
        self._toggle_playlist_items()
        self._set_combo(self._codec_combo, opts.codec_preset)
        self._extra_args.setText(opts.extra_args)

    def save_options(self, opts: AdvancedOptions) -> None:
        opts.cookies_source = str(self._cookies_combo.currentData())
        opts.cookies_file = self._cookie_file_edit.text().strip()
        opts.clip_start = self._clip_start.text().strip()
        opts.clip_end = self._clip_end.text().strip()
        opts.subtitles = self._sub_toggle.isChecked()
        opts.subtitles_lang = str(self._sub_lang_combo.currentData())
        opts.embed_metadata = self._meta_toggle.isChecked()
        opts.sponsorblock = self._sb_toggle.isChecked()
        opts.playlist_mode = str(self._playlist_combo.currentData())
        opts.playlist_items = self._playlist_items.text().strip()
        opts.codec_preset = str(self._codec_combo.currentData())
        opts.extra_args = self._extra_args.text().strip()
