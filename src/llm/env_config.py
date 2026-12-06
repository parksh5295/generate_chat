"""Load local .env without third-party deps. Never commit secrets."""
from __future__ import annotations

import os
from pathlib import Path


def load_dotenv(path: Path | None = None) -> Path | None:
    """Parse KEY=VALUE lines into os.environ (does not override existing)."""
    root = Path(__file__).resolve().parents[2]
    candidates = [path] if path else [root / ".env", root / "app" / ".env"]
    loaded: Path | None = None
    for p in candidates:
        if p is None or not p.exists():
            continue
        for raw in p.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip("'").strip('"')
            if key and key not in os.environ:
                os.environ[key] = val
        loaded = p
        break
    return loaded


def get_env(*names: str, default: str = "") -> str:
    for name in names:
        val = (os.environ.get(name) or "").strip()
        if val:
            return val
    return default
