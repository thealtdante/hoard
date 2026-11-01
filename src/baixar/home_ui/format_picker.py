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

VIDEO_FORMATS: tuple[str, ...] = ("MP4", "MKV", "WEBM", "MOV")
AUDIO_FORMATS: tuple[str, ...] = ("MP3", "M4A", "OPUS", "FLAC", "WAV")

_MODE_BTN_STYLE = (
    "QPushButton {"
    "  background: transparent; color: #787878; border: none;"
    "  border-radius: 7px; padding: 6px 0; font-size: 12px; font-weight: 600;"
    "}"
    "QPushButton:hover { color: #D4D4D4; }"
    "QPushButton:checked { background: #1A1A1A; color: #F5F5F5; }"
)

_CHIP_STYLE = (
    "QPushButton {"
    "  background: #0A0A0A; color: #8A8A8A; border: 1px solid #1D1D1D;"
    "  border-radius: 8px; padding: 6px 14px; font-size: 12px; font-weight: 500;"
    "}"
    "QPushButton:hover { color: #E5E5E5; border-color: #323232; background: #111111; }"
    "QPushButton:checked {"
    "  background: #F2F2F2; color: #000000; border-color: #F2F2F2; font-weight: 600;"
    "}"
)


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
        mode_frame = QFrame(self)
        mode_frame.setObjectName("ModeSwitch")
        mode_frame.setStyleSheet(
            "QFrame#ModeSwitch {"
            "  background: #080808; border: 1px solid #1A1A1A; border-radius: 9px;"
            "}"
        )
        mode_layout = QHBoxLayout(mode_frame)
        mode_layout.setContentsMargins(3, 3, 3, 3)
        mode_layout.setSpacing(3)

        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)

        self._video_btn = self._make_mode_button("Vídeo", "video", checked=True)
        self._audio_btn = self._make_mode_button("Áudio", "audio", checked=False)
        mode_layout.addWidget(self._video_btn, 1)
        mode_layout.addWidget(self._audio_btn, 1)
        layout.addWidget(mode_frame)

        # Format section label + chips row
        fmt_header = QLabel("FORMATO", self)
        fmt_header.setStyleSheet(
            "color: #5C5C5C; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; background: transparent;"
        )
        layout.addWidget(fmt_header)

        self._chips_container = QWidget(self)
        self._chips_layout = QHBoxLayout(self._chips_container)
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(8)
        self._chip_group = QButtonGroup(self)
        self._chip_group.setExclusive(True)
        layout.addWidget(self._chips_container)

        self._rebuild_chips()

    @property
    def current_mode(self) -> str:
        return self._mode

    @property
    def current_format(self) -> str:
        return self._selected_by_mode[self._mode]

    def _make_mode_button(self, text: str, mode: str, checked: bool) -> QPushButton:
        btn = QPushButton(text, self)
        btn.setCheckable(True)
        btn.setChecked(checked)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setStyleSheet(_MODE_BTN_STYLE)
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
            chip.setStyleSheet(_CHIP_STYLE)
            chip.clicked.connect(lambda _=False, f=fmt: self._on_format_selected(f))
            self._chip_group.addButton(chip)
            self._chips_layout.addWidget(chip)

        self._chips_layout.addStretch(1)
