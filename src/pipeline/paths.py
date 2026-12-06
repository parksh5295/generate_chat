from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_ROOT = ROOT / "personas" / "private"
PUBLIC_ROOT = ROOT / "personas"
TEMPLATE_DIR = PRIVATE_ROOT / "_template"

CHARACTERS_ROOT = PRIVATE_ROOT / "characters"
WORLDS_ROOT = PRIVATE_ROOT / "worlds"
STORIES_ROOT = PRIVATE_ROOT / "stories"
SESSIONS_ROOT = PRIVATE_ROOT / "sessions"


def character_dir(name: str) -> Path:
    return CHARACTERS_ROOT / name


def world_dir(name: str) -> Path:
    return WORLDS_ROOT / name


def story_dir(name: str) -> Path:
    return STORIES_ROOT / name


def session_dir(name: str) -> Path:
    return SESSIONS_ROOT / name


def require_character(name: str) -> Path:
    d = character_dir(name)
    if not d.exists():
        raise FileNotFoundError(f"캐릭터 없음: {d}")
    if not (d / "character.md").exists():
        raise FileNotFoundError(f"character.md 없음: {d / 'character.md'}")
    return d


def require_world(name: str) -> Path:
    d = world_dir(name)
    if not d.exists():
        raise FileNotFoundError(f"세계관 없음: {d}")
    if not (d / "world.md").exists():
        raise FileNotFoundError(f"world.md 없음: {d / 'world.md'}")
    return d


def require_story(name: str) -> Path:
    d = story_dir(name)
    if not d.exists():
        raise FileNotFoundError(f"스토리 없음: {d}")
    if not (d / "story.json").exists():
        raise FileNotFoundError(f"story.json 없음: {d / 'story.json'}")
    return d


def require_session(name: str) -> Path:
    d = session_dir(name)
    if not d.exists():
        raise FileNotFoundError(f"세션 없음: {d}")
    if not (d / "session.json").exists():
        raise FileNotFoundError(f"session.json 없음: {d / 'session.json'}")
    return d


# --- legacy persona helpers (public personas / pre-migration) ---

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
