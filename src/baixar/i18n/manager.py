"""Reactive cross-platform language manager for Hoard (PT-BR / EN)."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from baixar.i18n.strings_en import STRINGS_EN
from baixar.i18n.strings_pt import STRINGS_PT

SUPPORTED_LANGUAGES: tuple[str, ...] = ("pt", "en")


class LanguageManager(QObject):
    """Holds active UI language and notifies widgets to retranslate live."""

    language_changed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._lang = "pt"

    @property
    def current(self) -> str:
        return self._lang

    def set_language(self, lang: str) -> None:
        normalized = lang.strip().lower()
        if normalized not in SUPPORTED_LANGUAGES:
            normalized = "pt"
        if normalized == self._lang:
            return
        self._lang = normalized
        self.language_changed.emit(self._lang)

    def tr(self, key: str, **kwargs: object) -> str:
        catalog = STRINGS_EN if self._lang == "en" else STRINGS_PT
        template = catalog.get(key) or STRINGS_PT.get(key) or key
        if kwargs:
            try:
                return template.format(**kwargs)
            except (KeyError, ValueError):
                return template
        return template


i18n = LanguageManager()


def tr(key: str, **kwargs: object) -> str:
    """Translate a UI key using the active LanguageManager."""
    return i18n.tr(key, **kwargs)
