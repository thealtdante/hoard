"""In-app notification banner for new yt-dlp updates on startup."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QWidget

from baixar.i18n import i18n, tr
from baixar.settings_ui import CloseIconButton, ElidedLabel
from baixar.theme import ThemePalette, theme_manager


class UpdateBanner(QFrame):
    """Non-intrusive top banner shown when a newer yt-dlp release is available."""

    update_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("UpdateBanner")
        self.setFixedHeight(36)
        self.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(8)

        self._dot = QLabel("●", self)
        layout.addWidget(self._dot)

        self._msg = ElidedLabel("", self)
        layout.addWidget(self._msg, 1)

        self._update_btn = QPushButton(tr("banner.update_btn"), self)
        self._update_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_btn.setFixedHeight(24)
        self._update_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._update_btn.clicked.connect(self.update_requested.emit)
        layout.addWidget(self._update_btn)

        self._close_btn = CloseIconButton(self)
        self._close_btn.clicked.connect(self.hide)
        layout.addWidget(self._close_btn)

        self._latest_version = ""
        i18n.language_changed.connect(self._retranslate)
        theme_manager.theme_changed.connect(self.apply_theme)
        self.apply_theme(theme_manager.current)

    def show_update(self, version: str) -> None:
        self._latest_version = version
        self._msg.setText(tr("banner.update_msg", version=version))
        self._update_btn.setText(tr("banner.update_btn"))
        self._update_btn.setEnabled(True)
        self._update_btn.show()
        self.show()

    def set_updating(self, pct: int | None = None) -> None:
        self._update_btn.setEnabled(False)
        self._update_btn.setText(f"{pct}%" if pct is not None else tr("banner.updating"))
        self._msg.setText(tr("banner.updating"))

    def show_done(self, version: str, error: str = "") -> None:
        if error:
            self._msg.setText(tr("banner.update_fail"))
            self._update_btn.setText(tr("setup.btn_retry"))
            self._update_btn.setEnabled(True)
            return
        self._msg.setText(tr("banner.updated", version=version) if version else tr("deps.update_ok"))
        self._update_btn.hide()
        QTimer.singleShot(2500, self.hide)

    def _retranslate(self) -> None:
        if self.isVisible() and self._latest_version and self._update_btn.isVisible():
            self._msg.setText(tr("banner.update_msg", version=self._latest_version))
            if self._update_btn.isEnabled():
                self._update_btn.setText(tr("banner.update_btn"))

    def apply_theme(self, pal: ThemePalette) -> None:
        self.setStyleSheet(
            f"QFrame#UpdateBanner {{ background: {pal.surface};"
            f"  border: 1px solid {pal.border_strong}; border-radius: 9px; }}"
        )
        self._dot.setStyleSheet(f"color: {pal.accent}; font-size: 9px; background: transparent;")
        self._msg.setStyleSheet(
            f"color: {pal.text}; font-size: 11px; font-weight: 500; background: transparent;"
        )
        self._update_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.accent}; color: {pal.accent_text}; border: none;"
            "  border-radius: 6px; padding: 0 10px; font-size: 11px; font-weight: 600; }"
            f"QPushButton:hover {{ background: {pal.accent_hover}; }}"
            f"QPushButton:disabled {{ background: {pal.surface_alt}; color: {pal.text_subtle}; }}"
        )
