#!/usr/bin/env python3
"""Entry point — CLI for now; PySide6 UI later."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if __name__ == "__main__":
    runpy.run_path(str(ROOT / "scripts" / "private_chat.py"), run_name="__main__")
