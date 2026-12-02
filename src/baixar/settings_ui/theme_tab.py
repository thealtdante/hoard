"""Theme selector tab inside the Settings modal."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from baixar.i18n import i18n, tr
from baixar.theme import THEMES, ThemePalette, theme_manager

_THEME_I18N_KEYS: dict[str, tuple[str, str]] = {
    "default": ("theme.default", "theme.default_desc"),
    "whitemode": ("theme.light", "theme.light_desc"),
    "dark_oled_3d": ("theme.oled3d", "theme.oled3d_desc"),
    "hoard_crimson": ("theme.hoard", "theme.hoard_desc"),
    "nord_slate": ("theme.nord", "theme.nord_desc"),
}


class _SwatchDots(QWidget):
    """Three-circle color preview for a ThemePalette."""

    def __init__(self, swatches: tuple[str, str, str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._swatches = swatches
        self.setFixedSize(44, 16)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(QColor(128, 128, 128, 90), 1.0))
        for idx, hex_color in enumerate(self._swatches):
            painter.setBrush(QColor(hex_color))
            painter.drawEllipse(idx * 13 + 1, 2, 12, 12)


class _ThemeCard(QAbstractButton):
    """Selectable theme option card with swatch preview and active state."""

    def __init__(self, target: ThemePalette, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.target_theme = target
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedHeight(52)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        self._swatches = _SwatchDots(target.swatches, self)
        layout.addWidget(self._swatches)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)
        name_key, desc_key = _THEME_I18N_KEYS.get(target.key, ("", ""))
        self._name = QLabel(tr(name_key) if name_key else target.name, self)
        self._name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._name.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._sub = QLabel(tr(desc_key) if desc_key else target.subtitle, self)
        self._sub.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._sub.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text_col.addWidget(self._name)
        text_col.addWidget(self._sub)
        layout.addLayout(text_col, 1)

        self._badge = QLabel(tr("theme.active"), self)
        self._badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self._badge)

    def retranslate_ui(self) -> None:
        name_key, desc_key = _THEME_I18N_KEYS.get(self.target_theme.key, ("", ""))
        if name_key:
            self._name.setText(tr(name_key))
        if desc_key:
            self._sub.setText(tr(desc_key))
        self._badge.setText(tr("theme.active"))

    def apply_theme(self, active: ThemePalette) -> None:
        selected = active.key == self.target_theme.key
        self.setChecked(selected)
        self._badge.setVisible(selected)

        bg = active.surface_hover if selected else active.surface_alt
        border = active.accent if selected else active.border
        self.setStyleSheet(
            f"QAbstractButton {{ background: {bg}; border: 1px solid {border}; border-radius: 9px; }}"
            f"QAbstractButton:hover {{ border-color: {active.border_strong}; }}"
        )
        self._name.setStyleSheet(
            f"color: {active.text}; font-size: 12px; font-weight: 600; background: transparent;"
        )
        self._sub.setStyleSheet(
            f"color: {active.text_muted}; font-size: 11px; background: transparent;"
        )
        self._badge.setStyleSheet(
            f"color: {active.accent_text}; background: {active.accent};"
            " border-radius: 6px; padding: 2px 7px; font-size: 10px; font-weight: 600;"
        )

    def paintEvent(self, event: QPaintEvent) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        active = theme_manager.current
        selected = active.key == self.target_theme.key
        bg = QColor(active.surface_hover if selected else active.surface_alt)
        border = QColor(active.accent if selected else active.border)
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.2 if selected else 1.0))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 9, 9)


class ThemeSettingsTab(QWidget):
    """Settings -> Tema pane displaying Default + White Mode + 3 custom themes."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cards: list[_ThemeCard] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        container = QWidget(scroll)
        container.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(8)

        for palette in THEMES:
            card = _ThemeCard(palette, container)
            card.clicked.connect(lambda _=False, k=palette.key: theme_manager.set_theme(k))
            self._cards.append(card)
            layout.addWidget(card)

        layout.addStretch(1)
        scroll.setWidget(container)
        outer.addWidget(scroll)

        theme_manager.theme_changed.connect(self.apply_theme)
        i18n.language_changed.connect(self.retranslate_ui)
        self.apply_theme(theme_manager.current)

    def retranslate_ui(self, _lang: str = "") -> None:
        for card in self._cards:
            card.retranslate_ui()

    def apply_theme(self, palette: ThemePalette) -> None:
        for card in self._cards:
            card.apply_theme(palette)
            card.update()
