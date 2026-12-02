"""Main Home screen UI wired to the cross-platform download backend."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from baixar.downloader import DownloadProgress, DownloadResult
from baixar.home_ui.advanced_pills import AdvancedBar
from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.home_ui.format_picker import FormatPicker
from baixar.home_ui.pixel_logo import PixelHoardLogo
from baixar.home_ui.quality_slider import QualitySlider
from baixar.home_ui.update_banner import UpdateBanner
from baixar.home_ui.url_input import UrlInputBar
from baixar.i18n import i18n, tr
from baixar.settings_ui import GearIconButton
from baixar.theme import ThemePalette, theme_manager


class HomeView(QWidget):
    """Minimal themed download screen: URL/.txt input, formats, quality slider, Download."""

    download_requested = Signal(str, str, str, str, object)
    cancel_requested = Signal()
    settings_requested = Signal()
    advanced_requested = Signal()
    ytdlp_update_requested = Signal()

    def __init__(self, advanced_options: AdvancedOptions | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.advanced_options = advanced_options or AdvancedOptions()
        self._is_downloading = False
        self._last_output_dir: Path | None = None
        self.setAcceptDrops(True)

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

        # 0. In-app yt-dlp update banner + Pixel-art HOARD wordmark
        self.update_banner = UpdateBanner(panel)
        self.update_banner.update_requested.connect(self.ytdlp_update_requested.emit)
        layout.addWidget(self.update_banner)

        self._logo = PixelHoardLogo(panel)
        layout.addWidget(self._logo, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(8)

        # 1. URL / .txt batch input bar
        self._url_bar = UrlInputBar(panel)
        self._url_bar.submitted.connect(self._on_download_clicked)
        self._url_bar.activated.connect(self._logo.trigger_pulse)
        self._url_bar.changed.connect(self._on_input_changed)
        self._url_bar.invalid_batch.connect(self._show_hint)
        layout.addWidget(self._url_bar)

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

        self._last_mode = "video"
        self._format_picker.selection_changed.connect(self._on_picker_changed)
        layout.addWidget(self._options_card)

        # 3. Primary Download / Cancel button
        self._download_btn = QPushButton(tr("home.download"), panel)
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
        self._hint_label.setWordWrap(True)
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        info_row.addWidget(self._hint_label, 1)

        self._open_dir_btn = QPushButton(tr("home.open_folder"), self._status_box)
        self._open_dir_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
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

        # Slim bottom footer with gear on left and Advanced pill on right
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
        i18n.language_changed.connect(self._retranslate)
        self.apply_theme(theme_manager.current)

    def _retranslate(self) -> None:
        self._download_btn.setText(tr("home.cancel") if self._is_downloading else tr("home.download"))
        self._open_dir_btn.setText(tr("home.open_folder"))
        self.sync_advanced_pills()

    def apply_theme(self, pal: ThemePalette) -> None:
        bevel_card = f" border-top-color: {pal.bevel_top}; border-bottom: 2px solid {pal.bg};" if pal.is_3d else ""
        bevel_btn = (
            f" border-top: 1px solid {pal.accent_hover}; border-bottom: 3px solid {pal.accent_pressed};"
            if pal.is_3d
            else " border: none;"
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
        self._url_bar.focus_input()

    @property
    def current_url(self) -> str:
        return self._url_bar.url_text

    def set_defaults(
        self,
        mode: str,
        video_fmt: str,
        audio_fmt: str,
        video_quality: str,
        audio_quality: str,
    ) -> None:
        self._video_quality_pref = video_quality
        self._audio_quality_pref = audio_quality
        self._format_picker.set_defaults(mode, video_fmt, audio_fmt)
        self._apply_quality_for_mode(self._format_picker.current_mode)

    def set_default_quality(self, code: str, mode: str = "video") -> None:
        if mode == "audio":
            self._audio_quality_pref = code
        else:
            self._video_quality_pref = code
        if self._format_picker.current_mode == mode:
            self._quality_slider.set_quality_code(code)

    def _on_picker_changed(self, mode: str, fmt: str) -> None:
        self._quality_slider.set_mode_and_format(mode, fmt)
        if mode != self._last_mode:
            self._last_mode = mode
            self._apply_quality_for_mode(mode)

    def _apply_quality_for_mode(self, mode: str) -> None:
        target = getattr(self, "_audio_quality_pref", "320k") if mode == "audio" else getattr(self, "_video_quality_pref", "1080p")
        self._quality_slider.set_quality_code(target)

    def set_downloading(self, active: bool) -> None:
        self._is_downloading = active
        self._url_bar.set_interactive(not active)
        self._format_picker.setEnabled(not active)
        self._quality_slider.setEnabled(not active)
        self._download_btn.setText(tr("home.cancel") if active else tr("home.download"))
        if active:
            self._open_dir_btn.hide()
            self._progress_bar.setRange(0, 0)
            self._progress_bar.show()
            self._hint_label.setText(tr("dl.starting"))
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
            self._hint_label.setText(tr("home.cancelled"))
            return

        if result.success:
            self._progress_bar.setRange(0, 1000)
            self._progress_bar.setValue(1000)
            self._progress_bar.show()
            if result.summary:
                self._hint_label.setText(result.summary)
            else:
                name = result.filename[:42] + ("…" if len(result.filename) > 42 else "")
                self._hint_label.setText(tr("home.done_with_name", name=name) if name else tr("home.done"))
            self._open_dir_btn.show()
            self._logo.trigger_pulse()
        else:
            self._progress_bar.hide()
            self._open_dir_btn.hide()
            self._hint_label.setText(tr("home.error_prefix", error=result.error))

    def _show_hint(self, msg: str) -> None:
        self._progress_bar.hide()
        self._open_dir_btn.hide()
        self._hint_label.setText(msg)
        self._status_box.show()

    def _on_input_changed(self) -> None:
        if not self._is_downloading:
            self._status_box.hide()

    def _open_last_dir(self) -> None:
        if self._last_output_dir is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._last_output_dir)))

    def _on_download_clicked(self) -> None:
        if self._is_downloading:
            self._hint_label.setText(tr("home.cancelling"))
            self.cancel_requested.emit()
            return

        batch_file = self._url_bar.batch_file
        url = self._url_bar.url_text
        if batch_file is None and not url:
            self._show_hint(tr("home.invalid_url"))
            self._url_bar.focus_input()
            return

        self._logo.trigger_pulse()
        mode = self._format_picker.current_mode
        fmt = self._format_picker.current_format
        quality = self._quality_slider.current_option
        self.download_requested.emit(url, mode, fmt, quality.code, batch_file)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        mime = event.mimeData()
        if not self._is_downloading and mime and mime.hasUrls():
            for u in mime.urls():
                if u.isLocalFile() and Path(u.toLocalFile()).suffix.lower() == ".txt":
                    event.acceptProposedAction()
                    return
        super().dragEnterEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        mime = event.mimeData()
        if not self._is_downloading and mime and mime.hasUrls():
            for u in mime.urls():
                if u.isLocalFile():
                    p = Path(u.toLocalFile())
                    if p.suffix.lower() == ".txt" and p.is_file():
                        self._url_bar.load_batch_file(p)
                        event.acceptProposedAction()
                        return
        super().dropEvent(event)
