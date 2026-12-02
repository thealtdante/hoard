"""Settings -> Sobre tab with version, support coffee link, and yt-dlp supported sites."""

from __future__ import annotations

import sys

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from baixar import __version__
from baixar.deps.paths import platform_target
from baixar.i18n import i18n, tr
from baixar.settings_ui.widgets import ElidedLabel, ToggleSwitch
from baixar.theme import ThemePalette, theme_manager
from baixar.window import recommended_shortcut

SUPPORT_URL = "https://internetdozero.com.br/apoiar"
SUPPORTED_SITES_URL = "https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md"


def _coffee_icon(color_hex: str) -> QIcon:
    """Draw a crisp minimalist vector coffee cup icon (OS-agnostic)."""
    pm = QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color_hex), 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    # Steam lines
    painter.drawLine(QPointF(5.5, 2.2), QPointF(5.5, 4.0))
    painter.drawLine(QPointF(8.5, 1.8), QPointF(8.5, 4.0))

    # Cup body
    cup = QPainterPath()
    cup.moveTo(2.8, 5.8)
    cup.lineTo(11.2, 5.8)
    cup.lineTo(10.5, 11.8)
    cup.quadTo(10.3, 13.4, 8.7, 13.4)
    cup.lineTo(5.3, 13.4)
    cup.quadTo(3.7, 13.4, 3.5, 11.8)
    cup.closeSubpath()
    painter.drawPath(cup)

    # Handle
    painter.drawArc(QRectF(10.0, 6.8, 3.6, 4.0), -90 * 16, 180 * 16)
    painter.end()
    return QIcon(pm)


def _external_link_icon(color_hex: str) -> QIcon:
    """Draw a crisp minimalist external-link vector icon."""
    pm = QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color_hex), 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    painter.drawLine(QPointF(7.0, 3.5), QPointF(3.5, 3.5))
    painter.drawLine(QPointF(3.5, 3.5), QPointF(3.5, 12.5))
    painter.drawLine(QPointF(3.5, 12.5), QPointF(12.5, 12.5))
    painter.drawLine(QPointF(12.5, 12.5), QPointF(12.5, 9.0))

    painter.drawLine(QPointF(8.5, 7.5), QPointF(13.0, 3.0))
    painter.drawLine(QPointF(9.5, 3.0), QPointF(13.0, 3.0))
    painter.drawLine(QPointF(13.0, 3.0), QPointF(13.0, 6.5))
    painter.end()
    return QIcon(pm)


def _clipboard_icon(color_hex: str, copied: bool = False) -> QIcon:
    """Draw a minimalist vector clipboard (or checkmark when copied) icon."""
    pm = QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color_hex), 1.35, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if copied:
        painter.drawLine(QPointF(3.5, 8.5), QPointF(6.5, 11.5))
        painter.drawLine(QPointF(6.5, 11.5), QPointF(12.5, 4.5))
    else:
        painter.drawRoundedRect(QRectF(4.0, 3.5, 8.0, 10.0), 1.4, 1.4)
        painter.drawRoundedRect(QRectF(6.0, 2.0, 4.0, 2.2), 0.8, 0.8)

    painter.end()
    return QIcon(pm)


class AboutSettingsTab(QWidget):
    """Minimal real info pane inside Settings -> Sobre."""

    auto_update_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._os_name, self._arch = platform_target()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)

        self._title = QLabel(f"Hoard  v{__version__}", self)
        layout.addWidget(self._title)

        self._desc = QLabel(tr("about.subtitle"), self)
        self._desc.setWordWrap(True)
        layout.addWidget(self._desc)

        self._platform = QLabel(
            tr("about.version", version=__version__, platform=f"{self._os_name} ({self._arch})"),
            self,
        )
        layout.addWidget(self._platform)

        shortcut_row = QHBoxLayout()
        shortcut_row.setSpacing(8)
        self._shortcut_prefix = QLabel(tr("about.shortcut"), self)
        shortcut_row.addWidget(self._shortcut_prefix)

        self._shortcut_badge = QFrame(self)
        self._shortcut_badge.setObjectName("ShortcutBadge")
        badge_layout = QHBoxLayout(self._shortcut_badge)
        badge_layout.setContentsMargins(9, 3, 4, 3)
        badge_layout.setSpacing(6)

        self._shortcut_lbl = QLabel(recommended_shortcut(), self._shortcut_badge)
        badge_layout.addWidget(self._shortcut_lbl)

        self._copy_cmd_btn = QPushButton("", self._shortcut_badge)
        self._copy_cmd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._copy_cmd_btn.setFixedSize(22, 22)
        self._copy_cmd_btn.setIconSize(QSize(13, 13))
        self._copy_cmd_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._copy_cmd_btn.setToolTip(tr("about.copy_tip"))
        self._copy_cmd_btn.clicked.connect(self._copy_toggle_command)
        badge_layout.addWidget(self._copy_cmd_btn)

        shortcut_row.addWidget(self._shortcut_badge)
        shortcut_row.addStretch(1)
        layout.addLayout(shortcut_row)

        layout.addSpacing(4)

        actions = QHBoxLayout()
        actions.setSpacing(8)

        self._support_btn = QPushButton(f"  {tr('about.support')}", self)
        self._support_btn.setIconSize(QSize(15, 15))
        self._support_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._support_btn.setFixedHeight(32)
        self._support_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._support_btn.setToolTip(SUPPORT_URL)
        self._support_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SUPPORT_URL)))
        actions.addWidget(self._support_btn)

        self._sites_btn = QPushButton(f"  {tr('about.sites')}", self)
        self._sites_btn.setIconSize(QSize(14, 14))
        self._sites_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._sites_btn.setFixedHeight(32)
        self._sites_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._sites_btn.setToolTip(SUPPORTED_SITES_URL)
        self._sites_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(SUPPORTED_SITES_URL)))
        actions.addWidget(self._sites_btn)

        actions.addStretch(1)
        layout.addLayout(actions)

        upd_row = QHBoxLayout()
        upd_row.setSpacing(10)
        self._auto_upd_lbl = ElidedLabel(tr("about.auto_update"), self)
        upd_row.addWidget(self._auto_upd_lbl, 1)
        self._auto_upd_toggle = ToggleSwitch(checked=True, parent=self)
        self._auto_upd_toggle.toggled.connect(self.auto_update_changed.emit)
        upd_row.addWidget(self._auto_upd_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(upd_row)

        layout.addStretch(1)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def set_auto_update(self, enabled: bool) -> None:
        self._auto_upd_toggle.blockSignals(True)
        self._auto_upd_toggle.setChecked(enabled)
        self._auto_upd_toggle.blockSignals(False)

    def retranslate_ui(self, _lang: str = "") -> None:
        self._desc.setText(tr("about.subtitle"))
        self._platform.setText(
            tr("about.version", version=__version__, platform=f"{self._os_name} ({self._arch})")
        )
        self._shortcut_prefix.setText(tr("about.shortcut"))
        self._copy_cmd_btn.setToolTip(tr("about.copy_tip"))
        self._support_btn.setText(f"  {tr('about.support')}")
        self._sites_btn.setText(f"  {tr('about.sites')}")
        self._auto_upd_lbl.setText(tr("about.auto_update"))

    def _copy_toggle_command(self) -> None:
        if getattr(sys, "frozen", False):
            import os

            target = os.environ.get("APPIMAGE", "").strip() or sys.executable
            cmd = f'"{target}" --toggle'
        else:
            cmd = f'"{sys.executable}" -m baixar --toggle'
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(cmd)
        self._copy_cmd_btn.setIcon(_clipboard_icon("#28C840", copied=True))
        self._copy_cmd_btn.setToolTip(tr("about.copied_tip"))
        QTimer.singleShot(1600, self._reset_copy_icon)

    def _reset_copy_icon(self) -> None:
        self._copy_cmd_btn.setIcon(_clipboard_icon(theme_manager.current.text_muted))
        self._copy_cmd_btn.setToolTip(tr("about.copy_tip"))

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
        self._shortcut_prefix.setStyleSheet(
            f"color: {pal.text_subtle}; font-size: 11px; background: transparent;"
        )
        self._shortcut_badge.setStyleSheet(
            f"QFrame#ShortcutBadge {{ background: {pal.surface_alt};"
            f"  border: 1px solid {pal.border}; border-radius: 7px; }}"
        )
        self._shortcut_lbl.setStyleSheet(
            f"color: {pal.text}; font-size: 11px; font-weight: 600; background: transparent;"
        )
        self._copy_cmd_btn.setIcon(_clipboard_icon(pal.text_muted))
        self._copy_cmd_btn.setStyleSheet(
            "QPushButton { background: transparent; border: 1px solid transparent; border-radius: 6px; }"
            f"QPushButton:hover {{ border-color: {pal.border_strong}; background: {pal.surface_hover}; }}"
        )
        self._support_btn.setIcon(_coffee_icon(pal.accent_text))
        self._support_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.accent}; color: {pal.accent_text}; border: none;"
            "  border-radius: 8px; padding: 0 12px; font-size: 11px; font-weight: 600; }"
            f"QPushButton:hover {{ background: {pal.accent_hover}; }}"
            f"QPushButton:pressed {{ background: {pal.accent_pressed}; }}"
        )
        self._sites_btn.setIcon(_external_link_icon(pal.text_muted))
        self._sites_btn.setStyleSheet(
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 8px;"
            "  padding: 0 12px; font-size: 11px; font-weight: 500; }"
            f"QPushButton:hover {{ border-color: {pal.border_strong}; background: {pal.surface_hover}; }}"
        )
        self._auto_upd_lbl.setStyleSheet(
            f"color: {pal.text}; font-size: 12px; font-weight: 500; background: transparent;"
        )
