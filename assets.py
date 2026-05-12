"""Asset loader — loads and caches all textures and sounds at startup."""
from __future__ import annotations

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
_UI_NAMES   = ["icon_stats", "icon_menu", "icon_selected",
               "bar_fill", "bar_empty", "background", "overlay_bg"]
_SFX_NAMES  = ["button_nav", "button_select", "feed", "gift", "grumpy", "apology"]
_MUSIC_NAMES = ["win_jingle"]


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

    for state in _EVA_STATES:
        assets.textures[state] = _load_frames(eva_dir, state, _FALLBACK_EVA_COLOR)

    for name in _UI_NAMES:
        assets.textures[name] = [_load_surface(ui_dir / f"{name}.png", _FALLBACK_UI_COLOR)]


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
