"""Unit tests for cross-platform native desktop registration."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baixar.installer.native import _install_linux, _install_macos, _linux_desktop_entry


class TestNativeInstaller(unittest.TestCase):
    def test_linux_desktop_entry_contains_krunner_and_toggle_fields(self) -> None:
        entry = _linux_desktop_entry('"/opt/hoard/python" -m baixar')
        self.assertIn("Name=Hoard", entry)
        self.assertIn("Icon=hoard", entry)
        self.assertIn("StartupWMClass=Hoard", entry)
        self.assertIn("[Desktop Action Toggle]", entry)
        self.assertIn("--toggle", entry)

    def test_linux_install_writes_xdg_files_in_temp_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env = {"XDG_DATA_HOME": str(tmp_path / "share")}
            with mock.patch.dict(os.environ, env, clear=False), mock.patch(
                "pathlib.Path.home", return_value=tmp_path
            ), mock.patch("shutil.which", return_value=None):
                installed = _install_linux(Path("/usr/bin/python3"))
                desktop = tmp_path / "share" / "applications" / "hoard.desktop"
                png_256 = tmp_path / "share" / "icons" / "hicolor" / "256x256" / "apps" / "hoard.png"
                png_512 = tmp_path / "share" / "icons" / "hicolor" / "512x512" / "apps" / "hoard.png"
                launcher = tmp_path / ".local" / "bin" / "hoard"
                self.assertIn(desktop, installed)
                self.assertTrue(desktop.is_file())
                self.assertTrue(png_256.is_file())
                self.assertTrue(png_512.is_file())
                self.assertTrue(launcher.is_file())

    def test_macos_install_writes_app_bundle_in_temp_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with mock.patch("pathlib.Path.home", return_value=tmp_path):
                _install_macos(Path("/usr/bin/python3"))
                plist = tmp_path / "Applications" / "Hoard.app" / "Contents" / "Info.plist"
                exe = tmp_path / "Applications" / "Hoard.app" / "Contents" / "MacOS" / "Hoard"
                self.assertTrue(plist.is_file())
                self.assertTrue(exe.is_file())


if __name__ == "__main__":
    unittest.main()
