"""Unit tests for the bilingual i18n module (PT-BR / EN)."""

from __future__ import annotations

import unittest

from baixar.i18n import SUPPORTED_LANGUAGES, LanguageManager, tr
from baixar.i18n.strings_en import STRINGS_EN
from baixar.i18n.strings_pt import STRINGS_PT


class TestI18nCatalog(unittest.TestCase):
    def test_pt_and_en_have_identical_keys(self) -> None:
        pt_keys = set(STRINGS_PT.keys())
        en_keys = set(STRINGS_EN.keys())
        self.assertEqual(pt_keys, en_keys)

    def test_all_values_non_empty_strings(self) -> None:
        for key, value in STRINGS_PT.items():
            self.assertIsInstance(value, str, msg=key)
            self.assertTrue(value.strip(), msg=f"Empty PT string for {key}")
        for key, value in STRINGS_EN.items():
            self.assertIsInstance(value, str, msg=key)
            self.assertTrue(value.strip(), msg=f"Empty EN string for {key}")

    def test_supported_languages_constant(self) -> None:
        self.assertEqual(SUPPORTED_LANGUAGES, ("pt", "en"))


class TestLanguageManager(unittest.TestCase):
    def test_switch_language_and_format(self) -> None:
        mgr = LanguageManager()
        self.assertEqual(mgr.current, "pt")
        self.assertEqual(mgr.tr("set.tab.general"), "Geral")

        seen: list[str] = []
        mgr.language_changed.connect(seen.append)
        mgr.set_language("en")
        self.assertEqual(mgr.current, "en")
        self.assertEqual(seen, ["en"])
        self.assertEqual(mgr.tr("set.tab.general"), "General")

        # Unknown language falls back to pt
        mgr.set_language("xx")
        self.assertEqual(mgr.current, "pt")

    def test_tr_helper_respects_global_manager(self) -> None:
        from baixar.i18n import i18n

        original = i18n.current
        try:
            i18n.set_language("en")
            self.assertEqual(tr("win.close"), "Close")
            i18n.set_language("pt")
            self.assertEqual(tr("win.close"), "Fechar")
        finally:
            i18n.set_language(original)


if __name__ == "__main__":
    unittest.main()
