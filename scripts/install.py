"""Cross-platform installer script: registers Hoard as a native desktop app."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baixar.installer import install_native_app  # noqa: E402


def main() -> int:
    installed = install_native_app()
    if not installed:
        print("Nenhum arquivo instalado para esta plataforma.")
        return 1
    print("Hoard registrado no sistema:")
    for item in installed:
        print(f"  - {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
