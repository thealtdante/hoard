"""Settings -> Sobre tab with real version, platform info, and OS folder links."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from baixar import __version__
from baixar.config import config_file_path
from baixar.deps.paths import managed_bin_dir, platform_target
from baixar.theme import ThemePalette, theme_manager


class AboutSettingsTab(QWidget):
    """Minimal real info pane inside Settings -> Sobre."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        os_name, arch = platform_target()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(10)

        self._title = QLabel(f"Hoard  v{__version__}", self)
        layout.addWidget(self._title)

        self._desc = QLabel(
            "Downloader leve e multiplataforma em Python + PySide6 com yt-dlp, "
            "ffmpeg, mutagen, detecção automática de runtime JS e Modo Turbo via aria2.",
            self,
        )
        self._desc.setWordWrap(True)
        layout.addWidget(self._desc)

        self._platform = QLabel(f"Plataforma: {os_name} ({arch})", self)
        layout.addWidget(self._platform)

        actions = QHBoxLayout()
        actions.setSpacing(8)

        self._bin_btn = QPushButton("Pasta de binários", self)
        self._bin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._bin_btn.setFixedHeight(28)
        self._bin_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._bin_btn.clicked.connect(lambda: self._open_folder(managed_bin_dir()))
        actions.addWidget(self._bin_btn)

        self._cfg_btn = QPushButton("Pasta de config", self)
        self._cfg_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cfg_btn.setFixedHeight(28)
        self._cfg_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._cfg_btn.clicked.connect(lambda: self._open_folder(config_file_path().parent))
        actions.addWidget(self._cfg_btn)

        actions.addStretch(1)
        layout.addLayout(actions)
        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    def _open_folder(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def apply_theme(self, pal: ThemePalette) -> None:
        self._title.setStyleSheet(
            f"color: {pal.text}; font-size: 14px; font-weight: 600; background: transparent;"
        )
        self._desc.setStyleSheet(
            f"color: {pal.text_muted}; font-size: 12px; background: transparent;"
        )
        self._platform.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 11px; background: transparent;"
        )
        btn_style = (
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 7px;"
            "  padding: 0 10px; font-size: 11px; }"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong};"
            f"  background: {pal.surface_hover}; }}"
        )
        self._bin_btn.setStyleSheet(btn_style)
        self._cfg_btn.setStyleSheet(btn_style)
