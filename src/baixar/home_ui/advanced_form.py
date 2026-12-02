"""Form sections for yt-dlp Advanced Mode (cookies, clip, subtitles, playlist, codec)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from baixar.deps import DepResult
from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.home_ui.clip_picker import ClipPicker
from baixar.i18n import i18n, tr
from baixar.settings_ui import FolderIconButton, SelectBox, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager


def _cookies_options() -> tuple[tuple[str, str], ...]:
    return (
        ("none", tr("adv.cookies_none")),
        ("firefox", "Firefox"),
        ("chrome", "Chrome"),
        ("chromium", "Chromium"),
        ("edge", "Edge"),
        ("brave", "Brave"),
        ("safari", "Safari"),
        ("file", tr("adv.cookies_file")),
    )


def _sub_langs() -> tuple[tuple[str, str], ...]:
    return (
        ("pt", tr("adv.sub_pt")),
        ("en", tr("adv.sub_en")),
        ("auto", tr("adv.sub_auto")),
    )


def _codec_presets() -> tuple[tuple[str, str], ...]:
    return (
        ("auto", tr("adv.codec_auto")),
        ("compat", tr("adv.codec_compat")),
        ("compact", tr("adv.codec_compact")),
    )


def _playlist_options() -> tuple[tuple[str, str], ...]:
    return (
        ("single", tr("adv.pl_single")),
        ("all", tr("adv.pl_all")),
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
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._cookies_sec_lbl.setText(tr("adv.cookies_sec"))
        for idx, (_code, text) in enumerate(_cookies_options()):
            self._cookies_combo.setItemText(idx, text)
        self._cookie_file_edit.setPlaceholderText(tr("adv.cookies_file_ph"))
        self._pick_cookie_btn.setToolTip(tr("adv.cookies_file_dialog"))

        self._extras_sec_lbl.setText(tr("adv.extras_sec"))
        self._sub_lbl.setText(tr("adv.subtitles"))
        for idx, (_code, text) in enumerate(_sub_langs()):
            self._sub_lang_combo.setItemText(idx, text)
        self._meta_lbl.setText(tr("adv.embed_meta"))
        self._sb_lbl.setText(tr("adv.sponsorblock"))

        self._playlist_sec_lbl.setText(tr("adv.playlist_sec"))
        for idx, (_code, text) in enumerate(_playlist_options()):
            self._playlist_combo.setItemText(idx, text)
        self._playlist_items.setPlaceholderText(tr("adv.pl_items_ph"))

        self._codec_sec_lbl.setText(tr("adv.codec_sec"))
        for idx, (_code, text) in enumerate(_codec_presets()):
            self._codec_combo.setItemText(idx, text)

        self._power_sec_lbl.setText(tr("adv.extra_sec"))
        self._extra_args.setPlaceholderText(tr("adv.extra_ph"))

    def apply_theme(self, pal: ThemePalette) -> None:
        input_style = (
            f"QLineEdit {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 10px; font-size: 12px; }}"
            f"QLineEdit:focus {{ border-color: {pal.border_strong}; }}"
            f"QLineEdit:disabled {{ color: {pal.text_subtle}; background: {pal.surface}; border-color: {pal.divider}; }}"
        )
        combo_style = (
            f"QComboBox {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; padding: 0 26px 0 10px; font-size: 12px; }}"
            f"QComboBox:hover {{ border-color: {pal.border_strong}; }}"
            f"QComboBox:disabled {{ background: {pal.bg}; color: {pal.text_subtle}; border-color: {pal.border}; }}"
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
        for edit in (self._cookie_file_edit, self._playlist_items, self._extra_args):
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
        self._cookies_sec_lbl = self._section_label(tr("adv.cookies_sec"))
        self._form.addWidget(self._cookies_sec_lbl)
        self._cookies_combo = SelectBox(self)
        self._cookies_combo.setFixedHeight(32)
        for code, text in _cookies_options():
            self._cookies_combo.addItem(text, code)
        self._cookies_combo.currentIndexChanged.connect(self._toggle_cookie_file_row)
        self._form.addWidget(self._cookies_combo)

        self._cookie_file_row = QWidget(self)
        file_layout = QHBoxLayout(self._cookie_file_row)
        file_layout.setContentsMargins(0, 0, 0, 0)
        file_layout.setSpacing(8)
        self._cookie_file_edit = QLineEdit(self._cookie_file_row)
        self._cookie_file_edit.setReadOnly(True)
        self._cookie_file_edit.setPlaceholderText(tr("adv.cookies_file_ph"))
        self._cookie_file_edit.setFixedHeight(32)
        file_layout.addWidget(self._cookie_file_edit, 1)

        self._pick_cookie_btn = FolderIconButton(self._cookie_file_row)
        self._pick_cookie_btn.setToolTip(tr("adv.cookies_file_dialog"))
        self._pick_cookie_btn.clicked.connect(self._pick_cookie_file)
        file_layout.addWidget(self._pick_cookie_btn)
        self._form.addWidget(self._cookie_file_row)

    def _build_clip_section(self) -> None:
        self._clip_picker = ClipPicker(self)
        self._form.addWidget(self._clip_picker)

    def set_probe_context(self, url: str, deps: dict[str, DepResult]) -> None:
        self._clip_picker.set_probe_context(
            url,
            deps,
            cookies_source=str(self._cookies_combo.currentData()),
            cookies_file=self._cookie_file_edit.text().strip(),
        )

    def _build_extras_section(self) -> None:
        self._extras_sec_lbl = self._section_label(tr("adv.extras_sec"))
        self._form.addWidget(self._extras_sec_lbl)

        sub_row = QHBoxLayout()
        self._sub_lbl = self._row_label(tr("adv.subtitles"))
        sub_row.addWidget(self._sub_lbl)
        sub_row.addStretch(1)
        self._sub_lang_combo = SelectBox(self)
        self._sub_lang_combo.setSizeAdjustPolicy(SelectBox.SizeAdjustPolicy.AdjustToContents)
        self._sub_lang_combo.setMinimumWidth(84)
        self._sub_lang_combo.setFixedHeight(28)
        for code, text in _sub_langs():
            self._sub_lang_combo.addItem(text, code)
        self._sub_lang_combo.setEnabled(False)
        sub_row.addWidget(self._sub_lang_combo)
        self._sub_toggle = ToggleSwitch(checked=False, parent=self)
        self._sub_toggle.toggled.connect(self._sub_lang_combo.setEnabled)
        sub_row.addWidget(self._sub_toggle)
        self._form.addLayout(sub_row)

        meta_row = QHBoxLayout()
        self._meta_lbl = self._row_label(tr("adv.embed_meta"))
        meta_row.addWidget(self._meta_lbl)
        meta_row.addStretch(1)
        self._meta_toggle = ToggleSwitch(checked=True, parent=self)
        meta_row.addWidget(self._meta_toggle)
        self._form.addLayout(meta_row)

        sb_row = QHBoxLayout()
        self._sb_lbl = self._row_label(tr("adv.sponsorblock"))
        sb_row.addWidget(self._sb_lbl)
        sb_row.addStretch(1)
        self._sb_toggle = ToggleSwitch(checked=False, parent=self)
        sb_row.addWidget(self._sb_toggle)
        self._form.addLayout(sb_row)

    def _build_playlist_section(self) -> None:
        self._playlist_sec_lbl = self._section_label(tr("adv.playlist_sec"))
        self._form.addWidget(self._playlist_sec_lbl)
        row = QHBoxLayout()
        row.setSpacing(8)
        self._playlist_combo = SelectBox(self)
        self._playlist_combo.setFixedHeight(32)
        for code, text in _playlist_options():
            self._playlist_combo.addItem(text, code)
        self._playlist_combo.currentIndexChanged.connect(self._toggle_playlist_items)
        row.addWidget(self._playlist_combo, 1)

        self._playlist_items = QLineEdit(self)
        self._playlist_items.setPlaceholderText(tr("adv.pl_items_ph"))
        self._playlist_items.setFixedHeight(32)
        row.addWidget(self._playlist_items, 1)
        self._form.addLayout(row)

    def _build_codec_section(self) -> None:
        self._codec_sec_lbl = self._section_label(tr("adv.codec_sec"))
        self._form.addWidget(self._codec_sec_lbl)
        self._codec_combo = SelectBox(self)
        self._codec_combo.setFixedHeight(32)
        for code, text in _codec_presets():
            self._codec_combo.addItem(text, code)
        self._form.addWidget(self._codec_combo)

    def _build_power_section(self) -> None:
        self._power_sec_lbl = self._section_label(tr("adv.extra_sec"))
        self._form.addWidget(self._power_sec_lbl)
        self._extra_args = QLineEdit(self)
        self._extra_args.setPlaceholderText(tr("adv.extra_ph"))
        self._extra_args.setFixedHeight(32)
        self._form.addWidget(self._extra_args)

    def _toggle_cookie_file_row(self) -> None:
        self._cookie_file_row.setVisible(self._cookies_combo.currentData() == "file")

    def _toggle_playlist_items(self) -> None:
        self._playlist_items.setEnabled(self._playlist_combo.currentData() == "all")

    def _pick_cookie_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, tr("adv.cookies_file_dialog"), "", tr("adv.cookies_file_filter")
        )
        if path:
            self._cookie_file_edit.setText(path)

    def _set_combo(self, combo: SelectBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def load_options(self, opts: AdvancedOptions) -> None:
        self._set_combo(self._cookies_combo, opts.cookies_source)
        self._cookie_file_edit.setText(opts.cookies_file)
        self._toggle_cookie_file_row()
        self._clip_picker.set_values(opts.clip_start, opts.clip_end, opts.clip_precise)
        self._sub_toggle.setChecked(opts.subtitles)
        self._sub_lang_combo.setEnabled(opts.subtitles)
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
        opts.clip_start = self._clip_picker.clip_start
        opts.clip_end = self._clip_picker.clip_end
        opts.clip_precise = self._clip_picker.clip_precise
        opts.subtitles = self._sub_toggle.isChecked()
        opts.subtitles_lang = str(self._sub_lang_combo.currentData())
        opts.embed_metadata = self._meta_toggle.isChecked()
        opts.sponsorblock = self._sb_toggle.isChecked()
        opts.playlist_mode = str(self._playlist_combo.currentData())
        opts.playlist_items = self._playlist_items.text().strip()
        opts.codec_preset = str(self._codec_combo.currentData())
        opts.extra_args = self._extra_args.text().strip()
