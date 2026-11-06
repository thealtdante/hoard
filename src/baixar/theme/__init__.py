"""Application theme capability."""

from baixar.theme.manager import ThemeManager, theme_manager
from baixar.theme.palette import THEMES, ThemePalette, get_theme

__all__ = ["THEMES", "ThemeManager", "ThemePalette", "get_theme", "theme_manager"]
