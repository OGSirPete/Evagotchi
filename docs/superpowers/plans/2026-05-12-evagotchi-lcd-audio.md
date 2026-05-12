# Evagotchi LCD & Audio Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the terminal display and numbered input with a pygame renderer targeting a 240×320 colour TFT, pixel-art sprite animation, 3-button navigation, and WAV sound effects — without touching any game-engine file.

**Architecture:** `display.py` and `input_handler.py` are replaced wholesale. A new `assets.py` module loads all PNGs and WAVs at startup with silent fallbacks for missing files. `config.json` controls desktop vs Pi mode with a single `"hardware"` flag. `main.py` gains a minimal icon-navigation step and init calls. All game-engine files (`eva.py`, `events.py`, `persistence.py`, `actions.py`, `minigames.py`) are untouched.

**Tech Stack:** Python 3.11, pygame >= 2.0, gpiozero (Pi only), stdlib `wave`/`zlib`/`struct` for placeholder generation.

---

## File Map

| Path | Action | Purpose |
|------|--------|---------|
| `requirements.txt` | Modify | Add `pygame>=2.0` |
| `config.json` | Create | Hardware config (desktop ↔ Pi, GPIO pins, screen size, animation FPS) |
| `make_placeholders.py` | Create | One-time script: generates placeholder PNGs and silent WAVs |
| `assets/textures/eva/` | Create | Eva sprite PNGs (placeholder: 1×1 coloured pixels) |
| `assets/textures/ui/` | Create | UI element PNGs (placeholder) |
| `assets/sounds/sfx/` | Create | WAV sound effects (placeholder: silent) |
| `assets/sounds/music/` | Create | WAV music tracks (placeholder: silent) |
| `assets.py` | Create | Loads, caches, and serves all textures and sounds |
| `tests/test_assets.py` | Create | Unit tests for fallbacks and frame auto-detection |
| `display.py` | Replace | pygame surface renderer (240×320 canvas, scaled to screen) |
| `input_handler.py` | Replace | pygame event loop (keyboard on desktop, GPIO on Pi) |
| `main.py` | Modify | Add init calls, icon navigation, and sound effect triggers |

---

## Task 1: Dependencies + Config

**Files:**
- Modify: `requirements.txt`
- Create: `config.json`

- [ ] **Step 1: Add pygame to `requirements.txt`**

```text
pytest>=7.0
pygame>=2.0
```

- [ ] **Step 2: Create `config.json`**

```json
{
  "hardware": "desktop",
  "screen": {
    "width": 240,
    "height": 320,
    "fps": 15,
    "scale": 2
  },
  "animations": {
    "idle_fps": 2,
    "happy_fps": 8,
    "grumpy_fps": 4,
    "sleeping_fps": 1,
    "happy_duration_ms": 2000
  },
  "gpio": {
    "left": 17,
    "right": 27,
    "select": 22
  },
  "sdl_fbdev": "/dev/fb1"
}
```

- [ ] **Step 3: Install dependencies**

Run: `pip install -r requirements.txt`

Expected: pygame installs. Verify with `python -c "import pygame; print(pygame.version.ver)"` — prints a version number.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt config.json
git commit -m "feat: pygame dependency and hardware config"
```

---

## Task 2: Placeholder Asset Generator

**Files:**
- Create: `make_placeholders.py`
- Creates: entire `assets/` directory tree

- [ ] **Step 1: Create `make_placeholders.py`**

```python
"""One-time script: creates placeholder sprite PNGs and silent WAV files."""
from __future__ import annotations

import struct
import wave
import zlib
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"


def _png_1x1(r: int, g: int, b: int) -> bytes:
    """Return bytes of a valid 1×1 RGB PNG using stdlib only."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    raw = b"\x00" + bytes([r, g, b])
    idat = chunk(b"IDAT", zlib.compress(raw))
    iend = chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend


def _write_png(path: Path, r: int, g: int, b: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(_png_1x1(r, g, b))
        print(f"  created {path}")
    else:
        print(f"  exists  {path}")


def _write_wav(path: Path, duration_ms: int = 100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        num_frames = int(44100 * duration_ms / 1000)
        with wave.open(str(path), "w") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(44100)
            f.writeframes(struct.pack("<" + "h" * num_frames, *([0] * num_frames)))
        print(f"  created {path}")
    else:
        print(f"  exists  {path}")


EVA_SPRITES = [
    ("baby_idle_0",   180, 100, 200),
    ("baby_idle_1",   170,  90, 190),
    ("baby_idle_2",   160,  80, 180),
    ("baby_happy_0",  255, 200, 100),
    ("baby_happy_1",  255, 220, 120),
    ("teen_idle_0",   100, 180, 200),
    ("teen_idle_1",    90, 170, 190),
    ("teen_idle_2",    80, 160, 180),
    ("teen_happy_0",  200, 255, 150),
    ("teen_happy_1",  210, 255, 160),
    ("adult_idle_0",  200, 100, 180),
    ("adult_idle_1",  190,  90, 170),
    ("adult_idle_2",  180,  80, 160),
    ("adult_happy_0", 255, 150, 200),
    ("adult_happy_1", 255, 160, 210),
    ("grumpy_0",      200,  50,  50),
    ("grumpy_1",      180,  40,  40),
    ("sleeping_0",     80,  80, 160),
    ("sleeping_1",     70,  70, 150),
]

UI_SPRITES = [
    ("icon_stats",    100, 200, 255),
    ("icon_menu",     100, 255, 150),
    ("icon_selected", 255, 255, 100),
    ("bar_fill",       80, 200,  80),
    ("bar_empty",      50,  50,  50),
    ("background",     15,  15,  35),
    ("overlay_bg",      0,   0,   0),
]

SFX   = ["button_nav", "button_select", "feed", "gift", "grumpy", "apology"]
MUSIC = ["win_jingle"]


def main() -> None:
    print("Eva sprites…")
    for name, r, g, b in EVA_SPRITES:
        _write_png(ASSETS / "textures" / "eva" / f"{name}.png", r, g, b)

    print("UI sprites…")
    for name, r, g, b in UI_SPRITES:
        _write_png(ASSETS / "textures" / "ui" / f"{name}.png", r, g, b)

    print("SFX…")
    for name in SFX:
        _write_wav(ASSETS / "sounds" / "sfx" / f"{name}.wav")

    print("Music…")
    for name in MUSIC:
        _write_wav(ASSETS / "sounds" / "music" / f"{name}.wav", duration_ms=500)

    print("\nDone. Replace these files with your real artwork and sounds.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run the script**

Run: `python make_placeholders.py`

Expected: prints a list of `created` lines, no errors.

- [ ] **Step 3: Verify file count**

Run: `python -c "from pathlib import Path; print(len(list(Path('assets').rglob('*.*'))), 'files')" `

Expected: `26 files` (19 PNGs + 7 WAVs).

- [ ] **Step 4: Commit**

```bash
git add make_placeholders.py assets/
git commit -m "feat: placeholder asset generator and initial asset stubs"
```

---

## Task 3: Asset Loader

**Files:**
- Create: `assets.py`
- Create: `tests/test_assets.py`

- [ ] **Step 1: Write failing tests — create `tests/test_assets.py`**

```python
"""Tests for assets.py — uses SDL dummy drivers so no display is required."""
from __future__ import annotations

import os
import struct
import wave
import zlib
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

pygame.init()  # initialise once for the whole module


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_png(path: Path) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    raw = b"\x00" + bytes([200, 0, 200])
    idat = chunk(b"IDAT", zlib.compress(raw))
    iend = chunk(b"IEND", b"")
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend)


def _make_wav(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(44100)
        f.writeframes(struct.pack("<100h", *([0] * 100)))


# ── get_frames ────────────────────────────────────────────────────────────────

def test_get_frames_unknown_state_returns_one_fallback_surface():
    from assets import Assets, get_frames
    a = Assets()
    frames = get_frames(a, "nonexistent_state")
    assert len(frames) == 1
    assert isinstance(frames[0], pygame.Surface)


def test_get_frames_known_state_returns_loaded_frames():
    from assets import Assets, get_frames
    a = Assets(textures={"teen_idle": [pygame.Surface((32, 32))]})
    frames = get_frames(a, "teen_idle")
    assert len(frames) == 1


# ── frame auto-detection ──────────────────────────────────────────────────────

def test_load_all_detects_two_frames(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    eva_dir = tmp_path / "textures" / "eva"
    _make_png(eva_dir / "teen_idle_0.png")
    _make_png(eva_dir / "teen_idle_1.png")

    from assets import load_all
    a = load_all({})
    assert len(a.textures["teen_idle"]) == 2


def test_load_all_stops_scanning_at_gap(tmp_path, monkeypatch):
    """Frame scanning must stop at the first missing index, not skip gaps."""
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    eva_dir = tmp_path / "textures" / "eva"
    _make_png(eva_dir / "grumpy_0.png")
    # grumpy_1.png intentionally absent

    from assets import load_all
    a = load_all({})
    assert len(a.textures["grumpy"]) == 1


def test_load_all_missing_sprite_dir_falls_back(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")
    # No assets directory at all

    from assets import load_all
    a = load_all({})
    assert len(a.textures["baby_idle"]) == 1
    assert isinstance(a.textures["baby_idle"][0], pygame.Surface)


# ── sound fallbacks ───────────────────────────────────────────────────────────

def test_play_sfx_missing_sound_does_not_raise():
    from assets import Assets, play_sfx
    play_sfx(Assets(), "nonexistent")  # must not raise


def test_play_music_missing_track_does_not_raise():
    from assets import Assets, play_music
    play_music(Assets(), "win_jingle")  # must not raise


def test_load_all_loads_wav_when_present(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    _make_wav(tmp_path / "sounds" / "sfx" / "feed.wav")

    from assets import load_all
    a = load_all({})
    assert "feed" in a.sounds


def test_load_all_missing_wav_absent_from_sounds(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    from assets import load_all
    a = load_all({})
    assert "feed" not in a.sounds
```

- [ ] **Step 2: Run tests — verify they fail**

Run: `python -m pytest tests/test_assets.py -v`

Expected: `ModuleNotFoundError: No module named 'assets'` — all 9 tests fail or error.

- [ ] **Step 3: Create `assets.py`**

```python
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
    """Load and cache all textures and sounds. Call once at startup."""
    assets = Assets()
    _load_textures(assets)
    _load_sounds(assets)
    return assets


def get_frames(assets: Assets, state: str) -> list[pygame.Surface]:
    """Return all frames for a sprite state. Returns a 1-frame fallback if unknown."""
    if state in assets.textures:
        return assets.textures[state]
    return [_make_fallback(_FALLBACK_EVA_COLOR, (32, 32))]


def play_sfx(assets: Assets, name: str) -> None:
    """Play a sound effect by name. Silent no-op if not loaded."""
    sound = assets.sounds.get(name)
    if sound is not None:
        sound.play()


def play_music(assets: Assets, name: str) -> None:
    """Play a music track once. Silent no-op if not loaded."""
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
```

- [ ] **Step 4: Run asset tests — all should pass**

Run: `python -m pytest tests/test_assets.py -v`

Expected: 9 passed, 0 failed.

- [ ] **Step 5: Run full suite — confirm no regressions**

Run: `python -m pytest -v`

Expected: 95 passed (86 existing + 9 new), 0 failed.

- [ ] **Step 6: Commit**

```bash
git add assets.py tests/test_assets.py
git commit -m "feat: asset loader with fallbacks and frame auto-detection"
```

---

## Task 4: Display Renderer

**Files:**
- Replace: `display.py`

No unit tests — visual correctness is verified in Task 7.

- [ ] **Step 1: Replace `display.py`**

```python
"""pygame display renderer — replaces the terminal display stub."""
from __future__ import annotations

import time

import pygame

from assets import Assets, get_frames
from eva import EvaState, LifeStage

# ── module-level state ────────────────────────────────────────────────────────
_W: int = 240
_H: int = 320
_canvas: pygame.Surface | None = None   # logical 240×320 — all drawing targets this
_screen: pygame.Surface | None = None   # actual window (scaled on desktop)
_assets: Assets | None = None
_config: dict = {}
_clock:  pygame.time.Clock | None = None

_happy_until:  float = 0.0              # epoch seconds; happy sprite shown until this
_anim_frames:  dict[str, int]   = {}    # current frame index per state name
_anim_elapsed: dict[str, float] = {}    # elapsed since last frame advance per state

_selected_icon: int = 0                 # 0 = Stats, 1 = Menu
_canvas_snapshot: pygame.Surface | None = None  # saved before an overlay is drawn

# ── palette ───────────────────────────────────────────────────────────────────
_BG_COLOR     = (15,  15,  35)
_ICON_ROW_BG  = (20,  20,  20)
_OVERLAY_ALPHA = 180
_TEXT_COLOR   = (220, 220, 220)
_DIM_TEXT     = (130, 130, 130)
_HIGHLIGHT    = (255, 255, 100)
_STAT_COLORS  = {
    "Hunger":    (255, 165,   0),
    "Happiness": (255, 220,   0),
    "Energy":    (100, 200, 255),
    "Health":    (255,  80,  80),
}


# ── public API ────────────────────────────────────────────────────────────────

def init(config: dict, assets: Assets) -> None:
    """Initialise pygame display. Must be called once before any render function."""
    global _canvas, _screen, _assets, _config, _clock, _W, _H

    _config = config
    _assets = assets
    _W = config["screen"]["width"]
    _H = config["screen"]["height"]

    if config.get("hardware") == "pi":
        import os
        os.environ["SDL_FBDEV"]      = config.get("sdl_fbdev", "/dev/fb1")
        os.environ["SDL_VIDEODRIVER"] = "fbcon"
        os.environ["SDL_NOMOUSE"]    = "1"

    pygame.display.init()
    pygame.font.init()
    try:
        pygame.mixer.init()
    except Exception:
        pass

    scale   = _get_scale()
    _screen = pygame.display.set_mode((_W * scale, _H * scale))
    pygame.display.set_caption("Evagotchi")
    _canvas = pygame.Surface((_W, _H))
    _clock  = pygame.time.Clock()


def render_state(state: EvaState) -> None:
    """Draw Eva + icon row on the main screen."""
    _canvas.fill(_BG_COLOR)
    _draw_background()
    _draw_eva(state)
    _draw_icon_row()
    _present()


def render_stats_overlay(state: EvaState) -> None:
    """Draw semi-transparent stats overlay; Eva remains faintly visible behind it."""
    _draw_overlay_bg()
    font_t = pygame.font.SysFont(None, 30)
    font_s = pygame.font.SysFont(None, 22)
    font_h = pygame.font.SysFont(None, 18)

    title = font_t.render("── Stats ──", True, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, 20))

    stats = [
        ("Hunger",    state.hunger),
        ("Happiness", state.happiness),
        ("Energy",    state.energy),
        ("Health",    state.health),
    ]
    for i, (label, value) in enumerate(stats):
        _draw_stat_row(label, value, 65 + i * 50, _STAT_COLORS[label], font_s)

    hint = font_h.render("[Select] to close", True, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))
    _present()


def render_sleeping() -> None:
    """Full sleeping screen."""
    _canvas.fill((5, 5, 20))
    _draw_eva_sprite("sleeping")
    font = pygame.font.SysFont(None, 24)
    msg = font.render("Eva is sleeping…",   True, (100, 100, 200))
    sub = font.render("Come back at 8 AM.", True, _DIM_TEXT)
    _canvas.blit(msg, (_W // 2 - msg.get_width() // 2, _H - 110))
    _canvas.blit(sub, (_W // 2 - sub.get_width() // 2, _H -  85))
    _present()


def render_menu(options: list[str]) -> None:
    """Draw semi-transparent menu overlay showing the first option highlighted.
    input_handler.get_choice() takes over navigation from here.
    """
    _save_snapshot()
    _draw_menu_overlay(options, selected=0)
    _present()


def render_message(msg: str) -> None:
    """Show a brief message overlay and trigger the happy animation."""
    global _happy_until
    happy_ms = _config.get("animations", {}).get("happy_duration_ms", 2000)
    _happy_until = time.time() + happy_ms / 1000.0

    _draw_overlay_bg()
    font = pygame.font.SysFont(None, 26)
    hint = pygame.font.SysFont(None, 18)
    lines = _wrap_text(msg, font, _W - 40)
    y = _H // 2 - len(lines) * 18
    for line in lines:
        surf = font.render(f'"{line}"', True, _TEXT_COLOR)
        _canvas.blit(surf, (_W // 2 - surf.get_width() // 2, y))
        y += 34
    h = hint.render("[Select] to continue", True, _DIM_TEXT)
    _canvas.blit(h, (_W // 2 - h.get_width() // 2, _H - 50))
    _present()


def clear_screen() -> None:
    """No-op — pygame manages its own frame lifecycle."""
    pass


# ── icon-row helpers (called by input_handler) ────────────────────────────────

def set_selected_icon(idx: int) -> None:
    global _selected_icon
    _selected_icon = idx % 2


def get_selected_icon() -> int:
    return _selected_icon


def redraw_icon_row() -> None:
    """Re-draw only the icon row and flip. Used during icon navigation."""
    _draw_icon_row()
    _present()


# ── menu-overlay helpers (called by input_handler.get_choice) ─────────────────

def update_menu_overlay(options: list[str], selected: int) -> None:
    """Restore the pre-overlay snapshot, re-draw the menu overlay with new selection, flip."""
    _restore_snapshot()
    _draw_menu_overlay(options, selected)
    _present()


# ── internals ─────────────────────────────────────────────────────────────────

def _get_scale() -> int:
    if _config.get("hardware") == "pi":
        return 1
    return _config.get("screen", {}).get("scale", 1)


def _present() -> None:
    scale = _get_scale()
    if scale > 1:
        scaled = pygame.transform.scale(_canvas, (_W * scale, _H * scale))
        _screen.blit(scaled, (0, 0))
    else:
        _screen.blit(_canvas, (0, 0))
    pygame.display.flip()
    _clock.tick(_config["screen"]["fps"])


def _draw_background() -> None:
    frames = _assets.textures.get("background")
    if frames and frames[0]:
        bg = pygame.transform.scale(frames[0], (_W, _H))
        _canvas.blit(bg, (0, 0))


def _get_current_state_name(state: EvaState) -> str:
    if state.is_locked_out:
        return "grumpy"
    stage = state.life_stage.value  # "baby" | "teen" | "adult"
    if time.time() < _happy_until:
        return f"{stage}_happy"
    return f"{stage}_idle"


def _anim_fps_for(state_name: str) -> float:
    anims = _config.get("animations", {})
    if "idle"     in state_name: return float(anims.get("idle_fps",     2))
    if "happy"    in state_name: return float(anims.get("happy_fps",    8))
    if "grumpy"   in state_name: return float(anims.get("grumpy_fps",   4))
    return                               float(anims.get("sleeping_fps", 1))


def _advance_frame(state_name: str) -> int:
    dt       = 1.0 / max(1, _config.get("screen", {}).get("fps", 15))
    fps      = _anim_fps_for(state_name)
    elapsed  = _anim_elapsed.get(state_name, 0.0) + dt
    dur      = 1.0 / fps
    frame    = _anim_frames.get(state_name, 0)
    while elapsed >= dur:
        elapsed -= dur
        frame   += 1
    _anim_elapsed[state_name] = elapsed
    _anim_frames[state_name]  = frame
    return frame % len(get_frames(_assets, state_name))


def _draw_eva(state: EvaState) -> None:
    _draw_eva_sprite(_get_current_state_name(state))


def _draw_eva_sprite(state_name: str) -> None:
    idx    = _advance_frame(state_name)
    frames = get_frames(_assets, state_name)
    sprite = frames[idx]
    char_h = _H - 50
    rw, rh = sprite.get_size()
    scale  = min((char_h * 0.70) / rh, (_W * 0.70) / rw)
    sw     = max(1, int(rw * scale))
    sh     = max(1, int(rh * scale))
    scaled = pygame.transform.scale(sprite, (sw, sh))
    _canvas.blit(scaled, ((_W - sw) // 2, (char_h - sh) // 2))


def _draw_icon_row() -> None:
    iy = _H - 50
    pygame.draw.rect(_canvas, _ICON_ROW_BG, (0, iy, _W, 50))
    font = pygame.font.SysFont(None, 18)
    icons = [("icon_stats", "Stats", _W // 4), ("icon_menu", "Menu", 3 * _W // 4)]
    for i, (tex, label, cx) in enumerate(icons):
        selected = (i == _selected_icon)
        color    = _HIGHLIGHT if selected else (60, 60, 60)
        pygame.draw.rect(_canvas, color, (cx - 18, iy + 4, 36, 30), 2)
        frames = _assets.textures.get(tex)
        if frames and frames[0]:
            icon = pygame.transform.scale(frames[0], (26, 24))
            _canvas.blit(icon, (cx - 13, iy + 7))
        lbl = font.render(label, True, _HIGHLIGHT if selected else _DIM_TEXT)
        _canvas.blit(lbl, (cx - lbl.get_width() // 2, iy + 34))


def _draw_overlay_bg() -> None:
    overlay = pygame.Surface((_W, _H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, _OVERLAY_ALPHA))
    _canvas.blit(overlay, (0, 0))


def _draw_stat_row(label: str, value: float, y: int, color: tuple, font: pygame.font.Font) -> None:
    bar_x, bar_w, bar_h = 90, _W - 110, 11
    lbl = font.render(label, True, _TEXT_COLOR)
    _canvas.blit(lbl, (10, y))
    pygame.draw.rect(_canvas, (40, 40, 40), (bar_x, y + 3, bar_w, bar_h))
    filled = int(max(0.0, min(100.0, value)) / 100.0 * bar_w)
    if filled > 0:
        pygame.draw.rect(_canvas, color, (bar_x, y + 3, filled, bar_h))
    val = font.render(str(int(value)), True, _TEXT_COLOR)
    _canvas.blit(val, (_W - 28, y))


def _draw_menu_overlay(options: list[str], selected: int) -> None:
    _draw_overlay_bg()
    font_t = pygame.font.SysFont(None, 26)
    font_i = pygame.font.SysFont(None, 28)
    font_h = pygame.font.SysFont(None, 18)

    title = font_t.render("── Menu ──", True, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, 30))

    item = font_i.render(f"< {options[selected]} >", True, _HIGHLIGHT)
    _canvas.blit(item, (_W // 2 - item.get_width() // 2, _H // 2 - 20))

    hint = font_h.render("[Select] to confirm", True, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))


def _save_snapshot() -> None:
    global _canvas_snapshot
    _canvas_snapshot = _canvas.copy()


def _restore_snapshot() -> None:
    if _canvas_snapshot is not None:
        _canvas.blit(_canvas_snapshot, (0, 0))


def _wrap_text(text: str, font: pygame.font.Font, max_w: int) -> list[str]:
    words, lines, current = text.split(), [], ""
    for word in words:
        test = f"{current} {word}".strip()
        if font.size(test)[0] <= max_w:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [text]
```

- [ ] **Step 2: Run full suite — no regressions**

Run: `python -m pytest -v`

Expected: 95 passed, 0 failed.

- [ ] **Step 3: Commit**

```bash
git add display.py
git commit -m "feat: pygame display renderer with sprite animation and overlay system"
```

---

## Task 5: Input Handler

**Files:**
- Replace: `input_handler.py`

No unit tests — requires a live pygame event loop. Verified in Task 7 smoke test.

- [ ] **Step 1: Replace `input_handler.py`**

```python
"""pygame input handler — replaces the terminal numbered-menu stub."""
from __future__ import annotations

import pygame

from assets import Assets, play_sfx

_config: dict = {}
_assets: Assets | None = None
_gpio_left   = None
_gpio_right  = None
_gpio_select = None


def init(config: dict, assets: Assets) -> None:
    """Initialise input. Call once after display.init()."""
    global _config, _assets, _gpio_left, _gpio_right, _gpio_select
    _config = config
    _assets = assets
    if config.get("hardware") == "pi":
        from gpiozero import Button
        gpio = config.get("gpio", {})
        _gpio_left   = Button(gpio.get("left",   17), pull_up=True, bounce_time=0.05)
        _gpio_right  = Button(gpio.get("right",  27), pull_up=True, bounce_time=0.05)
        _gpio_select = Button(gpio.get("select", 22), pull_up=True, bounce_time=0.05)


def get_icon_action() -> str:
    """Navigate the icon row with Left/Right, confirm with Select.
    Returns 'stats' or 'menu'.
    """
    from display import set_selected_icon, get_selected_icon, redraw_icon_row
    while True:
        btn = _wait_for_button()
        if btn == "left":
            set_selected_icon(0)
            play_sfx(_assets, "button_nav")
            redraw_icon_row()
        elif btn == "right":
            set_selected_icon(1)
            play_sfx(_assets, "button_nav")
            redraw_icon_row()
        elif btn == "select":
            play_sfx(_assets, "button_select")
            return "stats" if get_selected_icon() == 0 else "menu"


def get_choice(options: list[str]) -> int:
    """Left/Right scrolls through options, Select confirms. Returns 0-based index."""
    from display import update_menu_overlay
    idx = 0
    update_menu_overlay(options, idx)
    while True:
        btn = _wait_for_button()
        if btn == "left":
            idx = (idx - 1) % len(options)
            play_sfx(_assets, "button_nav")
            update_menu_overlay(options, idx)
        elif btn == "right":
            idx = (idx + 1) % len(options)
            play_sfx(_assets, "button_nav")
            update_menu_overlay(options, idx)
        elif btn == "select":
            play_sfx(_assets, "button_select")
            return idx


def wait_for_any_key() -> None:
    """Block until Select (or any button on Pi) is pressed."""
    _wait_for_button()


# ── internal ──────────────────────────────────────────────────────────────────

def _wait_for_button() -> str:
    if _config.get("hardware") == "pi":
        return _wait_gpio()
    return _wait_keyboard()


def _wait_keyboard() -> str:
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:                   return "left"
                if event.key == pygame.K_RIGHT:                  return "right"
                if event.key in (pygame.K_RETURN, pygame.K_SPACE): return "select"
        pygame.time.wait(16)


def _wait_gpio() -> str:
    while True:
        if _gpio_left   and _gpio_left.is_pressed:
            while _gpio_left.is_pressed:   pygame.time.wait(10)
            return "left"
        if _gpio_right  and _gpio_right.is_pressed:
            while _gpio_right.is_pressed:  pygame.time.wait(10)
            return "right"
        if _gpio_select and _gpio_select.is_pressed:
            while _gpio_select.is_pressed: pygame.time.wait(10)
            return "select"
        pygame.time.wait(16)
```

- [ ] **Step 2: Run full suite — no regressions**

Run: `python -m pytest -v`

Expected: 95 passed, 0 failed.

- [ ] **Step 3: Commit**

```bash
git add input_handler.py
git commit -m "feat: pygame 3-button input handler with GPIO support"
```

---

## Task 6: Update `main.py`

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Replace the import block at the top of `main.py`**

```python
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from eva import EvaState
from events import is_sleeping, get_life_stage, apply_decay
from persistence import save, load, is_save_present, DEFAULT_SAVE_PATH, SaveFileError
from actions import (
    load_foods, load_gifts, load_traits, load_trivia,
    feed, give_gift, apply_minigame_result, apologize, get_available_actions,
)
from minigames import play_reaction_game, play_trivia, play_rps
from display import (
    init as display_init,
    render_state, render_stats_overlay, render_sleeping,
    render_menu, render_message, clear_screen,
)
from input_handler import init as input_init, get_icon_action, get_choice, wait_for_any_key
from assets import load_all, play_sfx, play_music
```

- [ ] **Step 2: Add `_load_config()` helper — insert it just before `_split_elapsed()`**

```python
def _load_config() -> dict:
    path = Path(__file__).parent / "config.json"
    with open(path) as f:
        return json.load(f)
```

- [ ] **Step 3: Update `_run_minigame` to accept assets and play win_jingle**

Replace the existing `_run_minigame` function:

```python
def _run_minigame(state: EvaState, traits: dict, trivia_questions: list[dict], assets) -> None:
    options = ["Reaction game", "Trivia", "Rock-Paper-Scissors", "Back"]
    render_menu(options)
    choice = get_choice(options)
    if choice == 3:
        return
    if choice == 0:
        won = play_reaction_game(state.life_stage)
    elif choice == 1:
        won = play_trivia(trivia_questions)
    else:
        won = play_rps(traits.get("rps_bias", "rock"))
    apply_minigame_result(state, won)
    if won:
        play_music(assets, "win_jingle")
```

- [ ] **Step 4: Replace the `main()` function**

```python
def main() -> None:
    config = _load_config()
    assets = load_all(config)
    display_init(config, assets)
    input_init(config, assets)

    state = boot()
    foods            = load_foods()
    gifts            = load_gifts()
    traits           = load_traits()
    trivia_questions = load_trivia()
    last_tick        = datetime.now()

    while True:
        now     = datetime.now()
        elapsed = (now - last_tick).total_seconds()
        last_tick = now

        state.life_stage = get_life_stage(state.first_boot_date, now)

        if is_sleeping(now):
            apply_decay(state, elapsed, sleeping=True)
            save(state)
            render_sleeping()
            wait_for_any_key()
            continue

        was_locked = state.is_locked_out
        apply_decay(state, elapsed, sleeping=False)
        if not was_locked and state.is_locked_out:
            play_sfx(assets, "grumpy")
        save(state)

        render_state(state)

        # ── icon navigation ───────────────────────────────────────────────────
        icon = get_icon_action()
        if icon == "stats":
            render_stats_overlay(state)
            wait_for_any_key()
            continue
        # icon == "menu" — fall through to action flow
        # ─────────────────────────────────────────────────────────────────────

        actions = get_available_actions(state, now)
        if not actions:
            wait_for_any_key()
            continue

        render_menu(actions)
        choice = get_choice(actions)
        action = actions[choice]

        if action == "Feed":
            food_options = [f["name"] for f in foods] + ["Back"]
            render_menu(food_options)
            idx = get_choice(food_options)
            if idx < len(foods):
                feed(state, foods[idx], traits)
                play_sfx(assets, "feed")
                render_message(f"Mmmm, {foods[idx]['name']}!")

        elif action == "Play mini-game":
            _run_minigame(state, traits, trivia_questions, assets)

        elif action == "Put to sleep":
            render_message("Good night... 💤")
            save(state)

        elif action == "Give gift":
            gift_options = [g["name"] for g in gifts] + ["Back"]
            render_menu(gift_options)
            idx = get_choice(gift_options)
            if idx < len(gifts):
                give_gift(state, gifts[idx], traits)
                play_sfx(assets, "gift")
                render_message(f"Oh, {gifts[idx]['name']}! Thank you! 🎁")

        elif action == "Apologize":
            state, result = apologize(state, now)
            if result == "accepted":
                play_sfx(assets, "apology")
                render_message(traits.get("apology_response", "Fine..."))
            else:
                render_message(result)

        wait_for_any_key()
        save(state)
```

- [ ] **Step 5: Run full test suite**

Run: `python -m pytest -v`

Expected: 95 passed, 0 failed.

- [ ] **Step 6: Commit**

```bash
git add main.py
git commit -m "feat: wire pygame display and input, add sound triggers and icon navigation"
```

---

## Task 7: Integration Smoke Test

- [ ] **Step 1: Run full test suite**

Run: `python -m pytest -v`

Expected: 95 passed, 0 failed.

- [ ] **Step 2: Launch the game**

Run: `python main.py`

Expected:
- A pygame window opens at 480×640 (240×320 scaled 2×)
- Eva's sprite (magenta placeholder) is centred, filling most of the screen
- Icon row at the bottom shows Stats and Menu
- **Left/Right arrow keys** move the selection highlight between icons
- **Enter** on Stats opens the semi-transparent stats overlay (Eva faintly visible behind)
- **Enter** closes the overlay and returns to the main screen
- **Right → Enter** opens the Menu overlay
- **Left/Right** scrolls through actions (`< Feed >`, `< Play mini-game >`, etc.)
- **Enter** on Feed shows a food sub-menu; selecting a food shows a message overlay
- Stats reflect the change after returning to the main screen
- No exceptions in the terminal during normal play

- [ ] **Step 3: Final commit**

```bash
git add .
git commit -m "feat: evagotchi v2 — pygame LCD display, 3-button nav, sprite animation, WAV audio

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

---

## Deployment to Raspberry Pi

1. Copy the project to the Pi.
2. `pip install -r requirements.txt` (installs pygame and gpiozero).
3. Wire buttons to GPIO 17 (Left), 27 (Right), 22 (Select) with pull-up resistors.
4. Edit `config.json`: `"hardware": "desktop"` → `"hardware": "pi"`.
5. Confirm `"sdl_fbdev"` matches the TFT device node (typically `/dev/fb1`).
6. Run: `python main.py`.

---

## Replacing Placeholder Assets

Drop real artwork into `assets/textures/` using the same naming convention.
- **Eva sprites:** `assets/textures/eva/<state>_<frame>.png` (e.g. `teen_idle_0.png`)
- **UI elements:** `assets/textures/ui/<name>.png`
- **Sounds:** `assets/sounds/sfx/<name>.wav` and `assets/sounds/music/<name>.wav`

No code changes needed. `assets.py` auto-detects new animation frames on next launch.
