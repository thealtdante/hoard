"""Compact Advanced Mode trigger bar with dismissible active summary pills."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from baixar.home_ui.advanced_state import AdvancedOptions

_TRIGGER_STYLE = (
    "QPushButton {"
    "  background: transparent; color: #7E7E7E; border: 1px solid #1C1C1C;"
    "  border-radius: 8px; padding: 5px 12px; font-size: 11px; font-weight: 500;"
    "}"
    "QPushButton:hover { color: #F0F0F0; border-color: #323232; background: #101010; }"
)

_PILL_STYLE = (
    "QPushButton {"
    "  background: #141414; color: #D8D8D8; border: 1px solid #262626;"
    "  border-radius: 7px; padding: 4px 9px; font-size: 11px; font-weight: 500;"
    "}"
    "QPushButton:hover { background: #1E1E1E; border-color: #3C3C3C; color: #FFFFFF; }"
)


class AdvancedBar(QWidget):
    """Single clean row: 'Avançado' trigger + active option pills with quick clear."""

    open_requested = Signal()
    tag_cleared = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)

        self._trigger_btn = QPushButton("Avançado  ›", self)
        self._trigger_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._trigger_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._trigger_btn.setStyleSheet(_TRIGGER_STYLE)
        self._trigger_btn.clicked.connect(self.open_requested.emit)

        self._pills: list[QPushButton] = []
        self._layout.addWidget(self._trigger_btn)
        self._layout.addStretch(1)

    def sync_options(self, options: AdvancedOptions) -> None:
        for pill in self._pills:
            self._layout.removeWidget(pill)
            pill.deleteLater()
        self._pills.clear()

        tags = options.active_tags()
        # Show up to 3 pills inline + overflow counter so layout stays single-line
        visible = tags[:3]
        overflow = len(tags) - len(visible)

        for idx, (key, label) in enumerate(visible):
            pill = QPushButton(f"{label}  ×", self)
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            pill.setToolTip(f"Remover {label}")
            pill.setStyleSheet(_PILL_STYLE)
            pill.clicked.connect(lambda _=False, k=key: self.tag_cleared.emit(k))
            self._layout.insertWidget(1 + idx, pill)
            self._pills.append(pill)

        if overflow > 0:
            more = QPushButton(f"+{overflow}", self)
            more.setCursor(Qt.CursorShape.PointingHandCursor)
            more.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            more.setToolTip("Ver todas as opções avançadas")
            more.setStyleSheet(_PILL_STYLE)
            more.clicked.connect(self.open_requested.emit)
            self._layout.insertWidget(1 + len(visible), more)
            self._pills.append(more)
