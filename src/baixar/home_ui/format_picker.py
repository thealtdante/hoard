"""Media mode (Video/Audio) and output format selector for yt-dlp."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.i18n import i18n, tr
from baixar.theme import ThemePalette, theme_manager

VIDEO_FORMATS: tuple[str, ...] = ("MP4", "MKV", "WEBM", "MOV")
AUDIO_FORMATS: tuple[str, ...] = ("MP3", "M4A", "OPUS", "FLAC", "WAV")


class FormatPicker(QWidget):
    """Segmented Video/Audio switcher paired with yt-dlp container/codec chips."""

    selection_changed = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mode = "video"
        self._selected_by_mode = {"video": "MP4", "audio": "MP3"}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Segmented mode switch
        self._mode_frame = QFrame(self)
        self._mode_frame.setObjectName("ModeSwitch")
        mode_layout = QHBoxLayout(self._mode_frame)
        mode_layout.setContentsMargins(3, 3, 3, 3)
        mode_layout.setSpacing(3)

        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)

        self._video_btn = self._make_mode_button(tr("home.video"), "video", checked=True)
        self._audio_btn = self._make_mode_button(tr("home.audio"), "audio", checked=False)
        mode_layout.addWidget(self._video_btn, 1)
        mode_layout.addWidget(self._audio_btn, 1)
        layout.addWidget(self._mode_frame)

        # Format section label + chips row
        self._fmt_header = QLabel(tr("home.format"), self)
        layout.addWidget(self._fmt_header)

        self._chips_container = QWidget(self)
        self._chips_layout = QHBoxLayout(self._chips_container)
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(8)
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)
        layout.addWidget(self._chips_container)

        self._chip_style = ""
        self._rebuild_chips()
        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self._retranslate)
        self.apply_theme(theme_manager.current)

    def _retranslate(self) -> None:
        self._video_btn.setText(tr("home.video"))
        self._audio_btn.setText(tr("home.audio"))
        self._fmt_header.setText(tr("home.format"))

    def apply_theme(self, pal: ThemePalette) -> None:
        self._mode_frame.setStyleSheet(
            f"QFrame#ModeSwitch {{ background: {pal.bg}; border: 1px solid {pal.border}; border-radius: 9px; }}"
        )
        mode_btn_style = (
            f"QPushButton {{ background: transparent; color: {pal.text_muted}; border: none;"
            "  border-radius: 7px; padding: 6px 0; font-size: 12px; font-weight: 600; }"
            f"QPushButton:hover {{ color: {pal.text}; }}"
            f"QPushButton:checked {{ background: {pal.surface_hover}; color: {pal.text};"
            + (f" border-top: 1px solid {pal.bevel_top};" if pal.is_3d else "")
            + " }"
        )
        self._video_btn.setStyleSheet(mode_btn_style)
        self._audio_btn.setStyleSheet(mode_btn_style)
        self._fmt_header.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; background: transparent;"
        )
        bevel = f" border-top-color: {pal.bevel_top}; border-bottom: 2px solid {pal.bg};" if pal.is_3d else ""
        self._chip_style = (
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border};{bevel} border-radius: 8px;"
            "  padding: 6px 14px; font-size: 12px; font-weight: 500; }"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong};"
            f"  background: {pal.surface_hover}; }}"
            f"QPushButton:checked {{ background: {pal.accent}; color: {pal.accent_text};"
            f"  border: 1px solid {pal.accent}; font-weight: 600; }}"
        )
        for btn in self._chip_group.buttons():
            btn.setStyleSheet(self._chip_style)

    @property
    def current_mode(self) -> str:
        return self._mode

    @property
    def current_format(self) -> str:
        return self._selected_by_mode[self._mode]

    def set_defaults(self, mode: str, video_fmt: str, audio_fmt: str) -> None:
        if video_fmt in VIDEO_FORMATS:
            self._selected_by_mode["video"] = video_fmt
        if audio_fmt in AUDIO_FORMATS:
            self._selected_by_mode["audio"] = audio_fmt
        target_mode = mode if mode in ("video", "audio") else "video"
        self._mode = target_mode
        self._video_btn.setChecked(target_mode == "video")
        self._audio_btn.setChecked(target_mode == "audio")
        self._rebuild_chips()
        self.selection_changed.emit(self._mode, self.current_format)

    def _make_mode_button(self, text: str, mode: str, checked: bool) -> QPushButton:
        btn = QPushButton(text, self)
        btn.setCheckable(True)
        btn.setChecked(checked)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.clicked.connect(lambda: self._on_mode_selected(mode))
        self._mode_group.addButton(btn)
        return btn

    def _on_mode_selected(self, mode: str) -> None:
        if self._mode == mode:
            return
        self._mode = mode
        self._rebuild_chips()
        self.selection_changed.emit(self._mode, self.current_format)

    def _on_format_selected(self, fmt: str) -> None:
        self._selected_by_mode[self._mode] = fmt
        self.selection_changed.emit(self._mode, fmt)

    def _rebuild_chips(self) -> None:
        for btn in self._chip_group.buttons():
            self._chip_group.removeButton(btn)
            btn.deleteLater()

        while self._chips_layout.count():
            item = self._chips_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        formats = VIDEO_FORMATS if self._mode == "video" else AUDIO_FORMATS
        active = self._selected_by_mode[self._mode]

        for fmt in formats:
            chip = QPushButton(fmt, self._chips_container)
            chip.setCheckable(True)
            chip.setChecked(fmt == active)
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            chip.setStyleSheet(self._chip_style)
            chip.clicked.connect(lambda _=False, f=fmt: self._on_format_selected(f))
            self._chip_group.addButton(chip)
            self._chips_layout.addWidget(chip, 1)
