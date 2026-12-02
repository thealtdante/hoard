"""Footer right-aligned Advanced Mode trigger with dismissible active pills."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from baixar.home_ui.advanced_state import AdvancedOptions
from baixar.i18n import i18n, tr
from baixar.theme import ThemePalette, theme_manager

_TRIGGER_STYLE = (
    "QPushButton {"
    "  background: transparent; color: #7E7E7E; border: 1px solid #202020;"
    "  border-radius: 11px; padding: 3px 12px; font-size: 11px; font-weight: 500;"
    "}"
    "QPushButton:hover { color: #F2F2F2; border-color: #363636; background: #141414; }"
)

_PILL_STYLE = (
    "QPushButton {"
    "  background: #141414; color: #D4D4D4; border: 1px solid #262626;"
    "  border-radius: 10px; padding: 3px 9px; font-size: 10px; font-weight: 500;"
    "}"
    "QPushButton:hover { background: #1E1E1E; border-color: #3C3C3C; color: #FFFFFF; }"
)


class AdvancedBar(QWidget):
    """Right-aligned footer group: active option pills + 'Avançado' pill button."""

    open_requested = Signal()
    tag_cleared = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)

        self._trigger_btn = QPushButton(tr("home.advanced"), self)
        self._trigger_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._trigger_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._trigger_btn.setStyleSheet(_TRIGGER_STYLE)
        self._trigger_btn.clicked.connect(self.open_requested.emit)

        self._pills: list[QPushButton] = []
        self._pill_style = ""
        self._layout.addWidget(self._trigger_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(lambda: self._trigger_btn.setText(tr("home.advanced")))
        self.apply_theme(theme_manager.current)

    def apply_theme(self, pal: ThemePalette) -> None:
        self._trigger_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {pal.text_muted};"
            f"  border: 1px solid {pal.border}; border-radius: 11px;"
            "  padding: 3px 12px; font-size: 11px; font-weight: 500; }"
            f"QPushButton:hover {{ color: {pal.text}; border-color: {pal.border_strong};"
            f"  background: {pal.surface_hover}; }}"
        )
        self._pill_style = (
            f"QPushButton {{ background: {pal.surface_alt}; color: {pal.text};"
            f"  border: 1px solid {pal.border}; border-radius: 10px;"
            "  padding: 3px 9px; font-size: 10px; font-weight: 500; }"
            f"QPushButton:hover {{ background: {pal.surface_hover}; border-color: {pal.border_strong}; }}"
        )
        for pill in self._pills:
            pill.setStyleSheet(self._pill_style)

    def sync_options(self, options: AdvancedOptions) -> None:
        for pill in self._pills:
            self._layout.removeWidget(pill)
            pill.deleteLater()
        self._pills.clear()

        tags = options.active_tags()
        visible = tags[:2]
        overflow = len(tags) - len(visible)

        insert_pos = 0
        for key, label in visible:
            pill = QPushButton(f"{label}  ×", self)
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            pill.setToolTip(tr("adv.remove_tag_tip", label=label))
            pill.setStyleSheet(self._pill_style)
            pill.clicked.connect(lambda _=False, k=key: self.tag_cleared.emit(k))
            self._layout.insertWidget(insert_pos, pill, 0, Qt.AlignmentFlag.AlignVCenter)
            self._pills.append(pill)
            insert_pos += 1

        if overflow > 0:
            more = QPushButton(f"+{overflow}", self)
            more.setCursor(Qt.CursorShape.PointingHandCursor)
            more.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            more.setToolTip(tr("adv.more_tip"))
            more.setStyleSheet(self._pill_style)
            more.clicked.connect(self.open_requested.emit)
            self._layout.insertWidget(insert_pos, more, 0, Qt.AlignmentFlag.AlignVCenter)
            self._pills.append(more)
