"""Asset loader — loads and caches all textures and sounds at startup."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pygame

TEXTURES_DIR = Path(__file__).parent / "assets" / "textures"
SOUNDS_DIR   = Path(__file__).parent / "assets" / "sounds"

_FALLBACK_EVA_COLOR = (255,   0, 255, 255)   # magenta
_FALLBACK_UI_COLOR  = ( 50,  50,  50, 255)   # dark grey

_EVA_STATES = [
    "baby_idle",  "baby_happy",
    "teen_idle",  "teen_happy",
    "adult_idle", "adult_happy",
    "grumpy",     "sleeping",
]
_UI_NAMES   = ["icon_stats", "icon_menu", "icon_selected", "icon_gallery",
               "bar_fill", "bar_empty", "background", "overlay_bg"]
_SFX_NAMES  = ["button_nav", "button_select", "feed", "gift", "grumpy", "apology"]
_MUSIC_NAMES = ["win_jingle"]

# Eva sprite sheet: which spritesheet file to use for each life stage.
# All three stages share the same model for now.
# States without a life-stage prefix (grumpy, sleeping) are listed explicitly.
_EVA_SPRITESHEETS: dict[str, str] = {
    "baby":     "Eva Test",
    "teen":     "Eva Test",
    "adult":    "Eva Test",
    "grumpy":   "Eva Test",
    "sleeping": "Eva Test",
}

# Maps each game-state name to a (direction, animation) clip in the sprite sheet.
_EVA_STATE_CLIPS: dict[str, tuple[str, str]] = {
    "baby_idle":   ("down", "idle"),
    "baby_happy":  ("down", "walk"),
    "teen_idle":   ("down", "idle"),
    "teen_happy":  ("down", "walk"),
    "adult_idle":  ("down", "idle"),
    "adult_happy": ("down", "walk"),
    "grumpy":      ("down", "idle"),
    "sleeping":    ("down", "idle"),
}


@dataclass
class Assets:
    textures: dict[str, list[pygame.Surface]] = field(default_factory=dict)
    sounds:   dict[str, pygame.mixer.Sound]   = field(default_factory=dict)


def load_all(config: dict) -> Assets:
    """Load and cache all textures and sounds. Call once at startup.

    ``config`` is accepted for API consistency but asset loading is
    path-based and requires no runtime configuration.
    """
    assets = Assets()
    _load_textures(assets)
    _load_sounds(assets)
    return assets


def get_frames(assets: Assets, state: str) -> list[pygame.Surface]:
    """Return all frames for a sprite state. Returns a 1-frame fallback if unknown."""
    if state in assets.textures:
        return assets.textures[state]
    return [_make_fallback(_FALLBACK_EVA_COLOR, (32, 32))]


def play_sfx(assets: "Assets | None", name: str) -> None:
    """Play a sound effect by name. Silent no-op if not loaded or assets is None."""
    if assets is None:
        return
    sound = assets.sounds.get(name)
    if sound is not None:
        sound.play()


def play_music(assets: "Assets | None", name: str) -> None:
    """Play a music track once using a Sound channel (not pygame.mixer.music).
    Sufficient for short win jingles; replace with mixer.music if looping is needed.
    Silent no-op if not loaded or assets is None.
    """
    if assets is None:
        return
    sound = assets.sounds.get(name)
    if sound is not None:
        sound.play()


# ── internal ──────────────────────────────────────────────────────────────────

def _load_textures(assets: Assets) -> None:
    eva_dir = TEXTURES_DIR / "eva"
    ui_dir  = TEXTURES_DIR / "ui"
    sheet_dir = TEXTURES_DIR / "TestTexturas"

    # Pre-load all unique sprite sheets referenced by Eva stages.
    _sheet_clips: dict[str, dict[str, list[pygame.Surface]]] = {}
    for sheet_name in set(_EVA_SPRITESHEETS.values()):
        png  = sheet_dir / f"{sheet_name}.png"
        meta = sheet_dir / f"{sheet_name}.json"
        if png.exists() and meta.exists():
            _sheet_clips[sheet_name] = _load_spritesheet(png, meta, _FALLBACK_EVA_COLOR)

    for state in _EVA_STATES:
        stage = state.split("_")[0]  # "baby" | "teen" | "adult" | "grumpy" | "sleeping"
        sheet_name = _EVA_SPRITESHEETS.get(stage)
        clip_key   = None
        if sheet_name and state in _EVA_STATE_CLIPS:
            direction, animation = _EVA_STATE_CLIPS[state]
            clip_key = f"{direction}-{animation}"

        if sheet_name and clip_key and sheet_name in _sheet_clips:
            clips = _sheet_clips[sheet_name].get(clip_key)
            if clips:
                assets.textures[state] = clips
                continue

        # Fallback: individual PNG files.
        assets.textures[state] = _load_frames(eva_dir, state, _FALLBACK_EVA_COLOR)

    for name in _UI_NAMES:
        assets.textures[name] = [_load_surface(ui_dir / f"{name}.png", _FALLBACK_UI_COLOR)]


def _load_spritesheet(
    png_path: Path, json_path: Path, fallback_color: tuple
) -> dict[str, list[pygame.Surface]]:
    """Parse a sprite-sheet JSON + PNG and return clips keyed by '{direction}-{animation}'.

    Each clip is a list of ``pygame.Surface`` objects in frame order.
    Returns an empty dict on any error so callers can fall back gracefully.
    """
    try:
        sheet = pygame.image.load(str(png_path))
    except Exception:
        return {}

    try:
        with open(json_path, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        return {}

    clips: dict[str, list[pygame.Surface]] = {}
    for frame in data.get("frames", []):
        key  = f"{frame['direction']}-{frame['animation']}"
        w, h = frame["w"], frame["h"]
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.blit(sheet, (0, 0), (frame["x"], frame["y"], w, h))
        clips.setdefault(key, []).append(surf)

    return clips


def _load_frames(directory: Path, state: str, fallback_color: tuple) -> list[pygame.Surface]:
    """Auto-detect _0, _1, _2 … frames. Stops at first missing index."""
    frames: list[pygame.Surface] = []
    i = 0
    while True:
        path = directory / f"{state}_{i}.png"
        if not path.exists():
            break
        frames.append(_load_surface(path, fallback_color))
        i += 1
    if not frames:
        frames.append(_make_fallback(fallback_color, (32, 32)))
    return frames


def _load_surface(path: Path, fallback_color: tuple) -> pygame.Surface:
    try:
        return pygame.image.load(str(path))
    except Exception:
        return _make_fallback(fallback_color, (32, 32))


def _make_fallback(color: tuple, size: tuple[int, int]) -> pygame.Surface:
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    return surf


def _load_sounds(assets: Assets) -> None:
    sfx_dir   = SOUNDS_DIR / "sfx"
    music_dir = SOUNDS_DIR / "music"
    for name in _SFX_NAMES:
        _try_load_sound(assets, name, sfx_dir / f"{name}.wav")
    for name in _MUSIC_NAMES:
        _try_load_sound(assets, name, music_dir / f"{name}.wav")


def _try_load_sound(assets: Assets, name: str, path: Path) -> None:
    try:
        assets.sounds[name] = pygame.mixer.Sound(str(path))
    except Exception:
        pass  # silently skip missing or unloadable sounds
