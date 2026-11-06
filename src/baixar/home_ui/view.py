"""Main Home screen UI (frontend layout only — no download backend wired yet)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.home_ui.advanced_pills import AdvancedBar
from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.home_ui.format_picker import FormatPicker
from baixar.home_ui.pixel_logo import PixelHoardLogo
from baixar.home_ui.quality_slider import QualitySlider
from baixar.settings_ui import GearIconButton
from baixar.theme import ThemePalette, theme_manager


class HomeView(QWidget):
    """Minimal pure-black download screen: URL input, formats, quality slider, Download."""

    download_requested = Signal(str, str, str, str)
    settings_requested = Signal()
    advanced_requested = Signal()

    def __init__(self, advanced_options: AdvancedOptions | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.advanced_options = advanced_options or AdvancedOptions()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        content = QWidget(self)
        outer = QVBoxLayout(content)
        outer.setContentsMargins(32, 16, 32, 16)
        outer.setSpacing(0)
        outer.addStretch(1)

        center_row = QHBoxLayout()
        center_row.addStretch(1)

        self._panel = QWidget(self)
        self._panel.setFixedWidth(560)
        panel = self._panel
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # 0. Pixel-art HOARD wordmark
        self._logo = PixelHoardLogo(panel)
        layout.addWidget(self._logo, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(8)

        # 1. URL input box with inline Paste / Clear action
        self._input_frame = QFrame(panel)
        self._input_frame.setObjectName("UrlInputFrame")
        self._input_frame.setFixedHeight(46)
        input_row = QHBoxLayout(self._input_frame)
        input_row.setContentsMargins(14, 0, 8, 0)
        input_row.setSpacing(8)

        self._url_input = QLineEdit(self._input_frame)
        self._url_input.setPlaceholderText("Cole o link do vídeo ou áudio...")
        self._url_input.textChanged.connect(self._on_url_changed)
        self._url_input.returnPressed.connect(self._on_download_clicked)
        input_row.addWidget(self._url_input, 1)

        self._paste_btn = QPushButton("Colar", self._input_frame)
        self._paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paste_btn.setFixedHeight(28)
        self._paste_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._paste_btn.clicked.connect(self._on_paste_or_clear)
        input_row.addWidget(self._paste_btn)

        layout.addWidget(self._input_frame)

        # 2. Formats + Adaptive Quality Slider card
        self._options_card = QFrame(panel)
        self._options_card.setObjectName("OptionsCard")
        card_layout = QVBoxLayout(self._options_card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(18)

        self._format_picker = FormatPicker(self._options_card)
        card_layout.addWidget(self._format_picker)

        self._card_divider = QFrame(self._options_card)
        self._card_divider.setFixedHeight(1)
        card_layout.addWidget(self._card_divider)

        self._quality_slider = QualitySlider(self._options_card)
        card_layout.addWidget(self._quality_slider)

        self._format_picker.selection_changed.connect(
            self._quality_slider.set_mode_and_format
        )

        layout.addWidget(self._options_card)

        # 3. Primary Download button
        self._download_btn = QPushButton("Download", panel)
        self._download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._download_btn.setFixedHeight(44)
        self._download_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._download_btn.clicked.connect(self._on_download_clicked)
        layout.addWidget(self._download_btn)

        # Subtle feedback line (collapsed when empty so vertical center stays exact)
        self._hint_label = QLabel("", panel)
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hint_label.hide()
        layout.addWidget(self._hint_label)

        center_row.addWidget(panel)
        center_row.addStretch(1)

        outer.addLayout(center_row)
        outer.addStretch(1)
        root.addWidget(content, 1)

        # Slim bottom footer with gear icon on the left
        self._footer = QFrame(self)
        self._footer.setObjectName("HomeFooter")
        self._footer.setFixedHeight(38)
        footer_layout = QHBoxLayout(self._footer)
        footer_layout.setContentsMargins(10, 0, 12, 0)
        footer_layout.setSpacing(8)

        self._settings_btn = GearIconButton(self._footer)
        self._settings_btn.clicked.connect(self.settings_requested.emit)
        footer_layout.addWidget(self._settings_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        footer_layout.addStretch(1)

        self._advanced_bar = AdvancedBar(self._footer)
        self._advanced_bar.open_requested.connect(self.advanced_requested.emit)
        self._advanced_bar.tag_cleared.connect(self._on_advanced_tag_cleared)
        footer_layout.addWidget(self._advanced_bar, 0, Qt.AlignmentFlag.AlignVCenter)

        root.addWidget(self._footer)

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    def apply_theme(self, pal: ThemePalette) -> None:
        bevel_card = f" border-top-color: {pal.bevel_top}; border-bottom: 2px solid {pal.bg};" if pal.is_3d else ""
        bevel_btn = (
            f" border-top: 1px solid {pal.accent_hover}; border-bottom: 3px solid {pal.accent_pressed};"
            if pal.is_3d
            else " border: none;"
        )
        self._input_frame.setStyleSheet(
            f"QFrame#UrlInputFrame {{ background: {pal.surface}; border: 1px solid {pal.border};"
            f"{bevel_card} border-radius: 10px; }}"
            f"QFrame#UrlInputFrame:focus-within {{ border-color: {pal.border_strong}; }}"
        )
        self._url_input.setStyleSheet(
            f"QLineEdit {{ background: transparent; border: none; color: {pal.text};"
            f"  font-size: 13px; selection-background-color: {pal.border_strong}; }}"
        )
        self._paste_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 7px;"
            "  padding: 0 10px; font-size: 11px; font-weight: 500; }"
            f"QPushButton:hover {{ color: {pal.text}; background: {pal.surface_hover};"
            f"  border-color: {pal.border_strong}; }}"
        )
        self._options_card.setStyleSheet(
            f"QFrame#OptionsCard {{ background: {pal.surface}; border: 1px solid {pal.border};"
            f"{bevel_card} border-radius: 12px; }}"
        )
        self._card_divider.setStyleSheet(f"background: {pal.divider}; border: none;")
        self._download_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.accent}; color: {pal.accent_text};{bevel_btn}"
            "  border-radius: 10px; font-size: 13px; font-weight: 600; letter-spacing: 0.3px; }"
            f"QPushButton:hover {{ background: {pal.accent_hover}; }}"
            f"QPushButton:pressed {{ background: {pal.accent_pressed}; }}"
            f"QPushButton:disabled {{ background: {pal.surface_alt}; color: {pal.text_subtle}; }}"
        )
        self._hint_label.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 11px; background: transparent;"
        )
        self._footer.setStyleSheet(
            f"QFrame#HomeFooter {{ background: transparent; border: none; border-top: 1px solid {pal.divider}; }}"
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        target_w = max(400, min(820, int(self.width() * 0.68)))
        self._panel.setFixedWidth(target_w)

    def sync_advanced_pills(self) -> None:
        self._advanced_bar.sync_options(self.advanced_options)

    def _on_advanced_tag_cleared(self, key: str) -> None:
        self.advanced_options.clear_tag(key)
        self._advanced_bar.sync_options(self.advanced_options)

    def focus_input(self) -> None:
        self._logo.play_intro()
        self._url_input.setFocus()

    def _on_url_changed(self, text: str) -> None:
        has_text = bool(text.strip())
        self._paste_btn.setText("Limpar" if has_text else "Colar")
        if has_text:
            self._hint_label.clear()
            self._hint_label.hide()

    def _on_paste_or_clear(self) -> None:
        if self._url_input.text().strip():
            self._url_input.clear()
            self._url_input.setFocus()
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            pasted = clipboard.text().strip()
            if pasted:
                self._url_input.setText(pasted)
                self._logo.trigger_pulse()

    def _on_download_clicked(self) -> None:
        url = self._url_input.text().strip()
        if not url:
            self._hint_label.setText("Cole um link acima para iniciar.")
            self._hint_label.show()
            self._url_input.setFocus()
            return

        self._logo.trigger_pulse()
        mode = self._format_picker.current_mode
        fmt = self._format_picker.current_format
        quality = self._quality_slider.current_option
        self._hint_label.setText(
            f"Selecionado: {fmt} · {quality.detail_label} (backend ainda não conectado)"
        )
        self._hint_label.show()
        self.download_requested.emit(url, mode, fmt, quality.code)
