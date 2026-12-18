#!/usr/bin/env python3
"""VaultOs standalone GUI installer entry point (no installation of the tool itself required).

Run:  python vaultos_gui.py      (Windows / Linux, Python 3.8+ with tkinter)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> int:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("Python-Modul 'tkinter' fehlt. Linux: 'sudo apt install python3-tk' (Debian/Ubuntu) bzw. "
              "'sudo dnf install python3-tkinter' (Fedora). Windows: Python von python.org mit 'tcl/tk' installieren.")
        return 1
    from gui.app import main as run

    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
