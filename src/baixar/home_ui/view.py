"""Main Home screen UI (frontend layout only — no download backend wired yet)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baixar.downloader import DownloadProgress, DownloadResult
from baixar.home_ui.advanced_pills import AdvancedBar
from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.home_ui.format_picker import FormatPicker
from baixar.home_ui.pixel_logo import PixelHoardLogo
from baixar.home_ui.quality_slider import QualitySlider
from baixar.settings_ui import GearIconButton
from baixar.theme import ThemePalette, theme_manager


class HomeView(QWidget):
    """Minimal themed download screen: URL input, formats, quality slider, Download."""

    download_requested = Signal(str, str, str, str)
    cancel_requested = Signal()
    settings_requested = Signal()
    advanced_requested = Signal()

    def __init__(self, advanced_options: AdvancedOptions | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.advanced_options = advanced_options or AdvancedOptions()
        self._is_downloading = False
        self._last_output_dir: Path | None = None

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

        # 4. Collapsible live download progress & result strip
        self._status_box = QWidget(panel)
        status_layout = QVBoxLayout(self._status_box)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setSpacing(6)

        self._progress_bar = QProgressBar(self._status_box)
        self._progress_bar.setRange(0, 1000)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setFixedHeight(4)
        self._progress_bar.hide()
        status_layout.addWidget(self._progress_bar)

        info_row = QHBoxLayout()
        info_row.setContentsMargins(0, 0, 0, 0)
        info_row.setSpacing(8)

        self._hint_label = QLabel("", self._status_box)
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        info_row.addWidget(self._hint_label, 1)

        self._open_dir_btn = QPushButton("Abrir pasta", self._status_box)
        self._open_dir_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_dir_btn.setFixedHeight(22)
        self._open_dir_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._open_dir_btn.clicked.connect(self._open_last_dir)
        self._open_dir_btn.hide()
        info_row.addWidget(self._open_dir_btn)

        status_layout.addLayout(info_row)
        self._status_box.hide()
        layout.addWidget(self._status_box)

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
            f"color: {pal.text_muted}; font-size: 11px; background: transparent;"
        )
        self._progress_bar.setStyleSheet(
            f"QProgressBar {{ background: {pal.border}; border: none; border-radius: 2px; }}"
            f"QProgressBar::chunk {{ background: {pal.accent}; border-radius: 2px; }}"
        )
        self._open_dir_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border_strong}; border-radius: 6px;"
            "  padding: 0 9px; font-size: 10px; font-weight: 500; }"
            f"QPushButton:hover {{ background: {pal.surface_hover}; }}"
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

    def set_default_quality(self, code: str) -> None:
        self._quality_slider.set_quality_code(code)

    def set_downloading(self, active: bool) -> None:
        self._is_downloading = active
        self._url_input.setEnabled(not active)
        self._paste_btn.setEnabled(not active)
        self._format_picker.setEnabled(not active)
        self._quality_slider.setEnabled(not active)
        self._download_btn.setText("Cancelar" if active else "Download")
        if active:
            self._open_dir_btn.hide()
            self._progress_bar.setRange(0, 0)  # indeterminate until first %
            self._progress_bar.show()
            self._hint_label.setText("Iniciando download...")
            self._status_box.show()
            self._logo.set_download_progress(0.02)
        else:
            self._logo.set_download_progress(None)

    def update_progress(self, prog: DownloadProgress) -> None:
        self._status_box.show()
        self._progress_bar.show()
        parts = [prog.stage]
        if prog.percent is not None:
            self._progress_bar.setRange(0, 1000)
            self._progress_bar.setValue(int(prog.percent * 10))
            self._logo.set_download_progress(prog.percent / 100.0)
            parts.append(f"{prog.percent:.1f}%")
        if prog.speed:
            parts.append(prog.speed)
        if prog.eta:
            parts.append(f"ETA {prog.eta}")
        self._hint_label.setText(" · ".join(parts))

    def show_download_result(self, result: DownloadResult) -> None:
        self.set_downloading(False)
        self._last_output_dir = result.output_dir
        self._status_box.show()

        if result.cancelled:
            self._progress_bar.hide()
            self._hint_label.setText("Download cancelado.")
            return

        if result.success:
            self._progress_bar.setRange(0, 1000)
            self._progress_bar.setValue(1000)
            self._progress_bar.show()
            name = result.filename[:42] + ("…" if len(result.filename) > 42 else "")
            self._hint_label.setText(f"Concluído · {name}" if name else "Download concluído!")
            self._open_dir_btn.show()
            self._logo.trigger_pulse()
        else:
            self._progress_bar.hide()
            self._open_dir_btn.hide()
            self._hint_label.setText(f"Erro: {result.error}")

    def _open_last_dir(self) -> None:
        if self._last_output_dir is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._last_output_dir)))

    def _on_url_changed(self, text: str) -> None:
        has_text = bool(text.strip())
        self._paste_btn.setText("Limpar" if has_text else "Colar")
        if has_text and not self._is_downloading:
            self._status_box.hide()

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
        if self._is_downloading:
            self._hint_label.setText("Cancelando...")
            self.cancel_requested.emit()
            return

        url = self._url_input.text().strip()
        if not url:
            self._progress_bar.hide()
            self._open_dir_btn.hide()
            self._hint_label.setText("Cole um link acima para iniciar.")
            self._status_box.show()
            self._url_input.setFocus()
            return

        self._logo.trigger_pulse()
        mode = self._format_picker.current_mode
        fmt = self._format_picker.current_format
        quality = self._quality_slider.current_option
        self.download_requested.emit(url, mode, fmt, quality.code)
