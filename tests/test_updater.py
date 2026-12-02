"""Unit tests for Hoard's GitHub Releases auto-updater."""

from __future__ import annotations

import unittest

from baixar.updater.checker import is_newer_version, parse_version_tuple, select_release_asset


class TestVersionComparison(unittest.TestCase):
    def test_parse_version_tuple(self) -> None:
        self.assertEqual(parse_version_tuple("v0.1.2"), (0, 1, 2))
        self.assertEqual(parse_version_tuple("0.2.0"), (0, 2, 0))
        self.assertEqual(parse_version_tuple("V1.0"), (1, 0))

    def test_is_newer_version(self) -> None:
        self.assertTrue(is_newer_version("v0.1.3", "0.1.2"))
        self.assertTrue(is_newer_version("0.2.0", "0.1.9"))
        self.assertFalse(is_newer_version("v0.1.2", "0.1.2"))
        self.assertFalse(is_newer_version("0.1.1", "0.1.2"))


class TestAssetSelection(unittest.TestCase):
    def setUp(self) -> None:
        self.assets = [
            {"name": "Hoard-linux-x86_64", "browser_download_url": "https://example/bin"},
            {"name": "Hoard-linux-x86_64.AppImage", "browser_download_url": "https://example/appimage"},
            {"name": "Hoard-windows-x86_64.exe", "browser_download_url": "https://example/exe"},
            {"name": "Hoard-macos.dmg", "browser_download_url": "https://example/dmg"},
        ]

    def test_selects_linux_binary_and_appimage(self) -> None:
        self.assertEqual(
            select_release_asset(self.assets, platform_name="linux", is_appimage=False),
            ("Hoard-linux-x86_64", "https://example/bin"),
        )
        self.assertEqual(
            select_release_asset(self.assets, platform_name="linux", is_appimage=True),
            ("Hoard-linux-x86_64.AppImage", "https://example/appimage"),
        )

    def test_selects_windows_and_macos(self) -> None:
        self.assertEqual(
            select_release_asset(self.assets, platform_name="win32", is_appimage=False),
            ("Hoard-windows-x86_64.exe", "https://example/exe"),
        )
        self.assertEqual(
            select_release_asset(self.assets, platform_name="darwin", is_appimage=False),
            ("Hoard-macos.dmg", "https://example/dmg"),
        )


if __name__ == "__main__":
    unittest.main()
