# Evagotchi — LCD & Audio Design Specification
**Date:** 2026-05-12
**Platform:** Raspberry Pi, 2.8–3.5" TFT SPI display (240×320px, color)
**Depends on:** `2026-05-11-evagotchi-design.md` (core game spec)

---

## Scope

This document covers the hardware presentation layer update. The game engine (`eva.py`, `events.py`, `persistence.py`, `actions.py`, `minigames.py`, `main.py`) is **not changed**. Only the two hardware-stub files are replaced and three new modules/folders are added.

### What changes
| File | Change |
|------|--------|
| `display.py` | Replaced — pygame surface renderer |
| `input_handler.py` | Replaced — pygame event loop + GPIO |

### What is added
| Path | Purpose |
|------|---------|
| `assets.py` | Asset loader — loads and caches all textures and sounds at startup |
| `config.json` | Hardware configuration — single flag switches desktop ↔ Pi |
| `assets/textures/` | All PNG sprites, fully replaceable |
| `assets/sounds/` | All WAV sound effects and music, fully replaceable |

---

## Design Pillars (from game-design-team review)

1. **Eva is always present.** The overlay system must be semi-transparent — Eva's sprite remains faintly visible behind Stats and Menu screens.
2. **Eva dominates the screen.** She fills the display. UI chrome (icon row, overlays) is minimal and non-intrusive.
3. **All assets are replaceable.** No texture or sound is hardcoded. Missing files fall back gracefully — the game never crashes due to a missing asset.

---

## Screen Layout (240×320px)

### Main screen

```
┌────────────────────────┐  240px wide
│                        │
│                        │
│                        │
│      [Eva sprite]      │  ~270px  — character zone
│    (large, centered)   │            animated, state-driven
│                        │
│                        │
│                        │
├────────────────────────┤
│      [📊]   [☰]       │   50px  — icon row
│      Stats  Menu       │            Left/Right selects, Select opens
└────────────────────────┘
```

### Stats overlay (semi-transparent — Eva visible behind)

```
┌────────────────────────┐
│  ── Stats ──           │
│                        │
│  Hunger    [████████░] │
│  Happiness [██████░░░] │
│  Energy    [███████░░] │
│  Health    [█████████] │
│                        │
│     [Select to close]  │
└────────────────────────┘
```

### Menu overlay (semi-transparent — Eva visible behind)

```
┌────────────────────────┐
│  ── Menu ──            │
│                        │
│  < Feed               >│  Left/Right scrolls available actions
│                        │
│     [Select to confirm]│
└────────────────────────┘
```

Sub-menus (e.g. food list after selecting Feed) use the same single-item Left/Right scroll pattern.

---

## Eva Sprite States

All sprites are drawn at **32×32px** and scaled to fill the character zone at runtime.

Animated states use numbered frame files (`_0.png`, `_1.png`, …). Single-frame states use only `_0.png`. `assets.py` auto-detects all available frames by scanning for the numbered suffix pattern.

| State | Trigger | Files |
|-------|---------|-------|
| `baby_idle` | Default during BABY stage | `baby_idle_0.png`, `baby_idle_1.png`, … |
| `baby_happy` | 2s after positive interaction (BABY) | `baby_happy_0.png`, … |
| `teen_idle` | Default during TEEN stage | `teen_idle_0.png`, … |
| `teen_happy` | 2s after positive interaction (TEEN) | `teen_happy_0.png`, … |
| `adult_idle` | Default during ADULT stage | `adult_idle_0.png`, … |
| `adult_happy` | 2s after positive interaction (ADULT) | `adult_happy_0.png`, … |
| `grumpy` | When `is_locked_out` is True | `grumpy_0.png`, … |
| `sleeping` | During sleep hours (22:00–08:00) | `sleeping_0.png`, … |

After a positive interaction, the happy sprite plays for **2000ms**, then returns to the idle sprite for the current life stage.

---

## Asset Folder Structure

```
assets/
  textures/
    eva/
      baby_idle_0.png
      baby_idle_1.png
      baby_idle_2.png
      baby_happy_0.png
      baby_happy_1.png
      teen_idle_0.png
      teen_idle_1.png
      teen_idle_2.png
      teen_happy_0.png
      teen_happy_1.png
      adult_idle_0.png
      adult_idle_1.png
      adult_idle_2.png
      adult_happy_0.png
      adult_happy_1.png
      grumpy_0.png
      grumpy_1.png
      sleeping_0.png
      sleeping_1.png
    ui/
      icon_stats.png        ← bottom row Stats icon
      icon_menu.png         ← bottom row Menu icon
      icon_selected.png     ← highlight ring for selected icon
      bar_fill.png          ← stat bar filled segment (tiled horizontally)
      bar_empty.png         ← stat bar empty segment (tiled horizontally)
      background.png        ← main screen background
      overlay_bg.png        ← semi-transparent overlay background (must have alpha)

  sounds/
    sfx/
      button_nav.wav        ← Left/Right navigation press
      button_select.wav     ← Select press
      feed.wav              ← feeding Eva
      gift.wav              ← giving a gift
      grumpy.wav            ← Eva enters grumpy lock-out
      apology.wav           ← apology accepted
    music/
      win_jingle.wav        ← plays after winning any mini-game
```

**Audio format rule:** All files in `sounds/` must be **WAV only**. No MP3 files. pygame's WAV decoder is zero-latency and has no codec overhead on Pi.

**Fallback rule:**
- Missing texture → render a solid colored rectangle (magenta for Eva sprites, dark grey for UI)
- Missing sound → silently skip playback
- The game never raises an exception due to a missing asset

---

## Animation System

Animation frame rate is configured per state in `config.json`. `assets.py` tracks the current frame index and elapsed time per active animation, advancing frames independently of the game loop tick rate.

| State | Default frame rate |
|-------|--------------------|
| `*_idle` | 2 FPS |
| `*_happy` | 8 FPS |
| `grumpy` | 4 FPS |
| `sleeping` | 1 FPS |

To add more frames to any animation: drop additional numbered PNGs into the correct folder. `assets.py` detects them automatically on next launch.

---

## Input System

### 3-button layout

| Button | Physical | Desktop key | Pi GPIO (default) |
|--------|----------|-------------|-------------------|
| Left | Navigate left / previous | ← Arrow | Pin 17 |
| Right | Navigate right / next | → Arrow | Pin 27 |
| Select | Confirm / open | Enter | Pin 22 |

GPIO pin numbers are configurable in `config.json`.

### Navigation model

| Context | Left | Right | Select |
|---------|------|-------|--------|
| Main screen (icon row) | Move to Stats icon | Move to Menu icon | Open selected icon |
| Stats overlay | — | — | Close overlay |
| Menu overlay | Previous action | Next action | Confirm action |
| Sub-menu (food/gift list) | Previous item | Next item | Confirm item / Back if on last item |

---

## `config.json`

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

**`hardware`** — `"desktop"` uses a pygame window + keyboard. `"pi"` uses the Linux framebuffer + GPIO via `gpiozero`. This is the only value that needs to change when deploying to hardware.

**`scale`** — Desktop only. Renders the 240×320 canvas at 2× (480×640) for comfortable development. Ignored in Pi mode.

**`sdl_fbdev`** — Pi only. Sets the `SDL_FBDEV` environment variable before pygame initialises, routing output to the correct SPI display device. Ignored in desktop mode.

---

## `assets.py` — Asset Loader

Single module responsible for all asset I/O. Nothing else in the codebase touches the filesystem for assets.

**Public interface:**

```python
def load_all(config: dict) -> Assets:
    """Load and cache all textures and sounds. Call once at startup."""

def get_frames(assets: Assets, state: str) -> list[pygame.Surface]:
    """Return all frames for a sprite state (e.g. 'teen_idle')."""

def play_sfx(assets: Assets, name: str) -> None:
    """Play a sound effect by name (e.g. 'feed'). Silent if not loaded."""

def play_music(assets: Assets, name: str) -> None:
    """Play a music track by name (e.g. 'win_jingle'). Silent if not loaded."""
```

`Assets` is a dataclass holding two dicts: `textures: dict[str, list[pygame.Surface]]` and `sounds: dict[str, pygame.mixer.Sound]`.

---

## `display.py` — Replaced Implementation

All original function signatures are preserved. Two new functions are added to support the icon navigation layer. `main.py` never calls pygame directly.

```python
def render_state(state: EvaState) -> None        # draws Eva + icon row (main screen)
def render_stats_overlay(state: EvaState) -> None # draws semi-transparent stats overlay over current frame
def render_sleeping() -> None                    # full sleeping screen
def render_menu(options: list[str]) -> None      # draws semi-transparent menu overlay (sub-menus too)
def render_message(msg: str) -> None             # brief on-screen message overlay
def clear_screen() -> None
```

---

## `input_handler.py` — Replaced Implementation

All original function signatures are preserved. One new function is added for the icon row.

```python
def get_icon_action() -> str        # Left/Right navigates icon row, Select confirms — returns "stats" or "menu"
def get_choice(options: list[str]) -> int  # Left/Right to scroll, Select to confirm — used inside Menu overlay and sub-menus
def wait_for_any_key() -> None      # Select to continue
```

### Updated `main.py` loop (minimal change)

The main loop gains one icon navigation step. Everything else stays the same:

```python
render_state(state)
icon = get_icon_action()          # user picks Stats or Menu

if icon == "stats":
    render_stats_overlay(state)
    wait_for_any_key()
    continue

# icon == "menu" — existing flow unchanged
actions = get_available_actions(state, now)
if not actions:
    wait_for_any_key()
    continue
render_menu(actions)
choice = get_choice(actions)
action = actions[choice]
# ... handle action as before
```

---

## Forbidden

- MP3 files anywhere in `assets/sounds/`
- Hardcoded asset paths outside `assets.py`
- pygame calls outside `display.py` and `input_handler.py`
- Any change to `eva.py`, `events.py`, `persistence.py`, `actions.py`, `minigames.py`, or `main.py`
- Opaque overlays that fully obscure Eva's sprite (overlay_bg must have alpha transparency)
