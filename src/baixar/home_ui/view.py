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
        input_frame = QFrame(panel)
        input_frame.setObjectName("UrlInputFrame")
        input_frame.setFixedHeight(46)
        input_frame.setStyleSheet(
            "QFrame#UrlInputFrame {"
            "  background: #080808; border: 1px solid #1E1E1E; border-radius: 10px;"
            "}"
            "QFrame#UrlInputFrame:focus-within { border-color: #3E3E3E; }"
        )
        input_row = QHBoxLayout(input_frame)
        input_row.setContentsMargins(14, 0, 8, 0)
        input_row.setSpacing(8)

        self._url_input = QLineEdit(input_frame)
        self._url_input.setPlaceholderText("Cole o link do vídeo ou áudio...")
        self._url_input.setStyleSheet(
            "QLineEdit {"
            "  background: transparent; border: none; color: #F2F2F2;"
            "  font-size: 13px; selection-background-color: #2E2E2E;"
            "}"
        )
        self._url_input.textChanged.connect(self._on_url_changed)
        self._url_input.returnPressed.connect(self._on_download_clicked)
        input_row.addWidget(self._url_input, 1)

        self._paste_btn = QPushButton("Colar", input_frame)
        self._paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paste_btn.setFixedHeight(28)
        self._paste_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._paste_btn.setStyleSheet(
            "QPushButton {"
            "  background: #141414; color: #A0A0A0; border: 1px solid #242424;"
            "  border-radius: 7px; padding: 0 10px; font-size: 11px; font-weight: 500;"
            "}"
            "QPushButton:hover { color: #F2F2F2; background: #1E1E1E; border-color: #343434; }"
        )
        self._paste_btn.clicked.connect(self._on_paste_or_clear)
        input_row.addWidget(self._paste_btn)

        layout.addWidget(input_frame)

        # 2. Formats + Adaptive Quality Slider card
        options_card = QFrame(panel)
        options_card.setObjectName("OptionsCard")
        options_card.setStyleSheet(
            "QFrame#OptionsCard {"
            "  background: #070707; border: 1px solid #1A1A1A; border-radius: 12px;"
            "}"
        )
        card_layout = QVBoxLayout(options_card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(18)

        self._format_picker = FormatPicker(options_card)
        card_layout.addWidget(self._format_picker)

        divider = QFrame(options_card)
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: #141414; border: none;")
        card_layout.addWidget(divider)

        self._quality_slider = QualitySlider(options_card)
        card_layout.addWidget(self._quality_slider)

        self._format_picker.selection_changed.connect(
            self._quality_slider.set_mode_and_format
        )

        layout.addWidget(options_card)

        # 2.5 Compact Advanced Mode trigger + active summary pills
        self._advanced_bar = AdvancedBar(panel)
        self._advanced_bar.open_requested.connect(self.advanced_requested.emit)
        self._advanced_bar.tag_cleared.connect(self._on_advanced_tag_cleared)
        layout.addWidget(self._advanced_bar)

        # 3. Primary Download button
        self._download_btn = QPushButton("Download", panel)
        self._download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._download_btn.setFixedHeight(44)
        self._download_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._download_btn.setStyleSheet(
            "QPushButton {"
            "  background: #F2F2F2; color: #000000; border: none;"
            "  border-radius: 10px; font-size: 13px; font-weight: 600;"
            "  letter-spacing: 0.3px;"
            "}"
            "QPushButton:hover { background: #FFFFFF; }"
            "QPushButton:pressed { background: #D8D8D8; }"
            "QPushButton:disabled { background: #141414; color: #4A4A4A; }"
        )
        self._download_btn.clicked.connect(self._on_download_clicked)
        layout.addWidget(self._download_btn)

        # Subtle feedback line (collapsed when empty so vertical center stays exact)
        self._hint_label = QLabel("", panel)
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hint_label.setStyleSheet(
            "color: #5C5C5C; font-size: 11px; background: transparent;"
        )
        self._hint_label.hide()
        layout.addWidget(self._hint_label)

        center_row.addWidget(panel)
        center_row.addStretch(1)

        outer.addLayout(center_row)
        outer.addStretch(1)
        root.addWidget(content, 1)

        # Slim bottom footer with gear icon on the left
        footer = QFrame(self)
        footer.setObjectName("HomeFooter")
        footer.setFixedHeight(38)
        footer.setStyleSheet(
            "QFrame#HomeFooter {"
            "  background: transparent; border: none; border-top: 1px solid #141414;"
            "}"
        )
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(10, 0, 12, 0)
        footer_layout.setSpacing(8)

        self._settings_btn = GearIconButton(footer)
        self._settings_btn.clicked.connect(self.settings_requested.emit)
        footer_layout.addWidget(self._settings_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        footer_layout.addStretch(1)

        root.addWidget(footer)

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
