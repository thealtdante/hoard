"""Frameless cross-platform window, single-instance IPC, and system tray capability."""

from baixar.window.frameless import FramelessWindow
from baixar.window.header import WindowHeader
from baixar.window.single_instance import SingleInstanceBridge
from baixar.window.tray import HoardTrayIcon, recommended_shortcut

__all__ = [
    "FramelessWindow",
    "HoardTrayIcon",
    "SingleInstanceBridge",
    "WindowHeader",
    "recommended_shortcut",
]