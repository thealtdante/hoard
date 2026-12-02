"""Adaptive drag slider for selecting video or audio download quality."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStyle,
    QStyleOptionSlider,
    QVBoxLayout,
    QWidget,
)

from baixar.i18n import i18n, tr
from baixar.settings_ui.widgets import ElidedLabel
from baixar.theme import ThemePalette, theme_manager


@dataclass(frozen=True)
class QualityOption:
    code: str
    short_label: str
    detail_label: str


VIDEO_QUALITIES: tuple[QualityOption, ...] = (
    QualityOption("360p", "360p", "360p · Compacto"),
    QualityOption("480p", "480p", "480p · SD"),
    QualityOption("720p", "720p", "720p · HD"),
    QualityOption("1080p", "1080p", "1080p · Full HD"),
    QualityOption("1440p", "1440p", "1440p · 2K"),
    QualityOption("2160p", "4K", "2160p · 4K UHD"),
    QualityOption("best", "Melhor", "Máxima disponível"),
)

LOSSY_AUDIO_QUALITIES: tuple[QualityOption, ...] = (
    QualityOption("96k", "96k", "96 kbps · Leve"),
    QualityOption("128k", "128k", "128 kbps · Padrão"),
    QualityOption("192k", "192k", "192 kbps · Boa"),
    QualityOption("256k", "256k", "256 kbps · Muito boa"),
    QualityOption("320k", "320k", "320 kbps · Alta"),
    QualityOption("best", "Melhor", "Máxima disponível"),
)

LOSSLESS_AUDIO_QUALITIES: tuple[QualityOption, ...] = (
    QualityOption("16bit", "16-bit", "16-bit · 44.1 kHz (CD)"),
    QualityOption("24bit", "24-bit", "24-bit · 48 kHz (Studio)"),
    QualityOption("best", "Original", "Original · Sem perdas"),
)

_SLIDER_STYLE = (
    "QSlider::groove:horizontal {"
    "  height: 4px; background: #1A1A1A; border-radius: 2px;"
    "}"
    "QSlider::sub-page:horizontal {"
    "  height: 4px; background: #EDEDED; border-radius: 2px;"
    "}"
    "QSlider::handle:horizontal {"
    "  background: #FFFFFF; border: 2px solid #000000;"
    "  width: 14px; height: 14px; margin: -6px 0; border-radius: 8px;"
    "}"
    "QSlider::handle:horizontal:hover {"
    "  background: #FFFFFF; border-color: #2A2A2A;"
    "}"
)


class _JumpSlider(QSlider):
    """QSlider that jumps directly to the clicked track position while keeping drag."""

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            groove = self.style().subControlRect(
                QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderGroove, self
            )
            span = max(1, groove.width())
            pos = int(event.position().x()) - groove.x()
            val = QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), pos, span)
            self.setValue(val)
        super().mousePressEvent(event)


class QualitySlider(QWidget):
    """Draggable quality slider that adapts its scale to Video / Audio format."""

    quality_changed = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._options: tuple[QualityOption, ...] = VIDEO_QUALITIES
        self._tick_labels: list[QPushButton] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)

        self._title = ElidedLabel(tr("home.quality"), self)
        header.addWidget(self._title, 1)

        self._value_badge = QLabel("", self)
        self._value_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        header.addWidget(self._value_badge)
        layout.addLayout(header)

        self._slider = _JumpSlider(Qt.Orientation.Horizontal, self)
        self._slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self._slider.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._slider.setSingleStep(1)
        self._slider.setPageStep(1)
        self._slider.valueChanged.connect(self._on_value_changed)
        layout.addWidget(self._slider)

        self._ticks_container = QWidget(self)
        self._ticks_layout = QHBoxLayout(self._ticks_container)
        self._ticks_layout.setContentsMargins(0, 0, 0, 0)
        self._ticks_layout.setSpacing(0)
        layout.addWidget(self._ticks_container)

        self.set_mode_and_format("video", "MP4")
        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self._retranslate)
        self.apply_theme(theme_manager.current)

    def _opt_short_label(self, opt: QualityOption) -> str:
        if opt.code == "best":
            return (
                tr("home.quality.orig_short")
                if self._options is LOSSLESS_AUDIO_QUALITIES
                else tr("home.quality.best_short")
            )
        return opt.short_label

    def _opt_detail_label(self, opt: QualityOption) -> str:
        if opt.code == "best":
            return (
                tr("home.quality.orig_detail")
                if self._options is LOSSLESS_AUDIO_QUALITIES
                else tr("home.quality.max")
            )
        key_map = {
            "360p": "home.quality.360p",
            "96k": "home.quality.96k",
            "128k": "home.quality.128k",
            "192k": "home.quality.192k",
            "256k": "home.quality.256k",
            "320k": "home.quality.320k",
        }
        key = key_map.get(opt.code)
        return tr(key) if key else opt.detail_label

    def _retranslate(self) -> None:
        self._title.setText(tr("home.quality"))
        for opt, lbl in zip(self._options, self._tick_labels):
            lbl.setText(self._opt_short_label(opt))
        self._sync_labels()

    def apply_theme(self, pal: ThemePalette) -> None:
        self._title.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 10px; font-weight: 600;"
            " letter-spacing: 1.0px; background: transparent;"
        )
        self._value_badge.setStyleSheet(
            f"color: {pal.text}; font-size: 12px; font-weight: 600; background: transparent;"
        )
        self._slider.setStyleSheet(
            f"QSlider::groove:horizontal {{ height: 4px; background: {pal.border}; border-radius: 2px; }}"
            f"QSlider::sub-page:horizontal {{ height: 4px; background: {pal.accent}; border-radius: 2px; }}"
            f"QSlider::handle:horizontal {{ background: {pal.accent}; border: 2px solid {pal.bg};"
            "  width: 14px; height: 14px; margin: -6px 0; border-radius: 8px; }"
            f"QSlider::handle:horizontal:hover {{ background: {pal.accent_hover}; border-color: {pal.border_strong}; }}"
        )
        self._sync_labels()

    @property
    def current_option(self) -> QualityOption:
        idx = max(0, min(len(self._options) - 1, self._slider.value()))
        return self._options[idx]

    def set_quality_code(self, code: str) -> None:
        for idx, opt in enumerate(self._options):
            if opt.code == code:
                self._slider.setValue(idx)
                return

    def set_mode_and_format(self, mode: str, fmt: str) -> None:
        if mode == "video":
            options = VIDEO_QUALITIES
            default_idx = 3  # 1080p
        elif fmt.upper() in ("FLAC", "WAV"):
            options = LOSSLESS_AUDIO_QUALITIES
            default_idx = 2  # Original
        else:
            options = LOSSY_AUDIO_QUALITIES
            default_idx = 4  # 320k

        self._options = options
        self._slider.blockSignals(True)
        self._slider.setRange(0, len(options) - 1)
        self._slider.setValue(default_idx)
        self._slider.blockSignals(False)

        self._rebuild_ticks()
        self._sync_labels()
        self.quality_changed.emit(self.current_option)

    def _rebuild_ticks(self) -> None:
        self._tick_labels.clear()
        while self._ticks_layout.count():
            item = self._ticks_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        for idx, opt in enumerate(self._options):
            btn = QPushButton(self._opt_short_label(opt), self._ticks_container)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.clicked.connect(lambda _=False, i=idx: self._slider.setValue(i))
            self._tick_labels.append(btn)
            self._ticks_layout.addWidget(btn, 1)

    def _on_value_changed(self, _value: int) -> None:
        self._sync_labels()
        self.quality_changed.emit(self.current_option)

    def _sync_labels(self) -> None:
        pal = theme_manager.current
        active_idx = self._slider.value()
        opt = self.current_option
        self._value_badge.setText(self._opt_detail_label(opt))

        for idx, btn in enumerate(self._tick_labels):
            color = pal.text if idx == active_idx else pal.text_subtle
            weight = "600" if idx == active_idx else "400"
            btn.setStyleSheet(
                f"QPushButton {{ color: {color}; font-size: 11px; font-weight: {weight};"
                "  background: transparent; border: none; padding: 2px 0; }"
                f"QPushButton:hover {{ color: {pal.text}; }}"
            )
