"""Package asset path resolution (OS-agnostic, zero hardcoded paths)."""

from __future__ import annotations

from pathlib import Path

_ASSETS_DIR = Path(__file__).resolve().parent


def icon_path(filename: str) -> Path:
    """Return the absolute path to a bundled icon asset."""
    return _ASSETS_DIR / "icons" / filename
