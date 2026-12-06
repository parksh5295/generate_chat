from __future__ import annotations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_ROOT = ROOT / "personas" / "private"
PUBLIC_ROOT = ROOT / "personas"
TEMPLATE_DIR = PRIVATE_ROOT / "_template"


def persona_dir(name: str) -> Path:
    """Resolve persona folder: private first, then public personas/<name>."""
    private = PRIVATE_ROOT / name
    if private.exists():
        return private
    public = PUBLIC_ROOT / name
    if public.exists():
        return public
    return private


def require_persona(name: str) -> Path:
    d = persona_dir(name)
    if not d.exists():
        raise FileNotFoundError(f"페르소나 없음: {d}")
    if not (d / "prompt.md").exists():
        raise FileNotFoundError(f"prompt.md 없음: {d / 'prompt.md'}")
    return d
