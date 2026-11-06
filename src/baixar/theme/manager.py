"""Reactive theme manager for live cross-widget theme switching."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from baixar.theme.palette import THEMES, ThemePalette, get_theme


class ThemeManager(QObject):
    """Holds the active ThemePalette and notifies all subscribed widgets."""

    theme_changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._current: ThemePalette = THEMES[0]

    @property
    def current(self) -> ThemePalette:
        return self._current

    def set_theme(self, key: str) -> None:
        palette = get_theme(key)
        if palette.key == self._current.key:
            return
        self._current = palette
        self.theme_changed.emit(palette)


theme_manager = ThemeManager()
