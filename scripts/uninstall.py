"""Cross-platform uninstaller script: removes Hoard native desktop registration."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baixar.installer import uninstall_native_app  # noqa: E402


def main() -> int:
    removed = uninstall_native_app()
    if not removed:
        print("Nenhum registro encontrado para remover.")
        return 0
    print("Registro removido:")
    for item in removed:
        print(f"  - {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
