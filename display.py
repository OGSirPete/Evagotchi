"""pygame display renderer — replaces the terminal display stub."""
from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path

import pygame

from assets import Assets, get_frames
from eva import EvaState
from strings import get_strings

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

_fonts: dict[int, pygame.font.Font] = {}
_scale: int = 1

# ── palette ───────────────────────────────────────────────────────────────────
_BG_COLOR     = (15,  15,  35)
_ICON_ROW_BG  = (20,  20,  20)
_OVERLAY_ALPHA = 180
_TEXT_COLOR   = (220, 220, 220)
_DIM_TEXT     = (130, 130, 130)
_HIGHLIGHT    = (255, 255, 100)
_STAT_COLORS  = {}  # Initialized in init()
_TOP_BAR_H    = 30
_FONT_PATH    = str(Path(__file__).parent / "assets" / "PressStart2P-Regular.ttf")


# ── public API ────────────────────────────────────────────────────────────────

def init(config: dict, assets: Assets) -> None:
    """Initialise pygame display. Must be called once before any render function."""
    global _canvas, _screen, _assets, _config, _clock, _W, _H, _fonts, _scale, _STAT_COLORS

    S = get_strings()
    _config = config
    _assets = assets
    _W = config["screen"]["width"]
    _H = config["screen"]["height"]

    # Initialize stat colors with localized names
    _STAT_COLORS = {
        S["ui"]["stat_hunger"]:    (255, 165,   0),
        S["ui"]["stat_happiness"]: (255, 220,   0),
        S["ui"]["stat_energy"]:    (100, 200, 255),
        S["ui"]["stat_health"]:    (255,  80,  80),
        S["ui"]["stat_hygiene"]:   (100, 220, 180),
    }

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

    _fonts = {
         8: pygame.font.Font(_FONT_PATH,  8),
        16: pygame.font.Font(_FONT_PATH, 16),
    }

    scale   = _get_scale()
    _screen = pygame.display.set_mode((_W * scale, _H * scale))
    pygame.display.set_caption(S["ui"]["window_title"])
    _canvas = pygame.Surface((_W, _H))
    _clock  = pygame.time.Clock()

    _scale = _get_scale()


def render_state(state: EvaState, now: datetime) -> None:
    """Draw Eva + top bar + icon row on the main screen."""
    _canvas.fill(_BG_COLOR)
    _draw_background()
    _draw_top_bar(state, now)
    _draw_eva(state)
    _draw_icon_row()
    _present()


def render_stats_overlay(state: EvaState) -> None:
    """Draw semi-transparent stats overlay; Eva remains faintly visible behind it."""
    S = get_strings()
    _save_snapshot()
    _draw_overlay_bg()
    font_t = _fonts[16]
    font_s = _fonts[8]
    font_h = _fonts[8]

    title = font_t.render(S["ui"]["stats_header"], False, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, 20))

    stats = [
        (S["ui"]["stat_hunger"],    state.hunger),
        (S["ui"]["stat_happiness"], state.happiness),
        (S["ui"]["stat_energy"],    state.energy),
        (S["ui"]["stat_health"],    state.health),
        (S["ui"]["stat_hygiene"],   state.hygiene),
    ]
    for i, (label, value) in enumerate(stats):
        _draw_stat_row(label, value, 55 + i * 42, _STAT_COLORS[label], font_s)

    hint = font_h.render(S["ui"]["stats_close_hint"], False, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))
    _present()


def render_sleeping() -> None:
    """Full sleeping screen."""
    S = get_strings()
    _canvas.fill((5, 5, 20))
    _draw_eva_sprite("sleeping")
    font = _fonts[8]
    msg  = font.render(S["ui"]["sleeping_message"],   False, (100, 100, 200))
    sub  = font.render(S["ui"]["sleeping_hint"],      False, _DIM_TEXT)
    wake = font.render(S["ui"]["sleeping_wake_hint"], False, _DIM_TEXT)
    _canvas.blit(msg,  (_W // 2 - msg.get_width()  // 2, _H - 120))
    _canvas.blit(sub,  (_W // 2 - sub.get_width()  // 2, _H -  95))
    _canvas.blit(wake, (_W // 2 - wake.get_width() // 2, _H -  65))
    _present()


def render_activity_busy(state: EvaState, now: datetime, remaining_seconds: float) -> None:
    """Show Eva with a countdown overlay while a timed activity is in progress."""
    S = get_strings()
    _canvas.fill(_BG_COLOR)
    _draw_background()
    _draw_top_bar(state, now)
    _draw_eva(state)
    _draw_icon_row()
    _draw_overlay_bg()
    font_t  = _fonts[8]
    font_s  = _fonts[8]
    font_h  = _fonts[8]
    font_cd = _fonts[16]
    title = font_t.render(S["ui"]["activity_busy_title"], False, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, _TOP_BAR_H + 20))
    task_surf = font_s.render(state.active_task, False, _HIGHLIGHT)
    _canvas.blit(task_surf, (_W // 2 - task_surf.get_width() // 2, _TOP_BAR_H + 55))
    mins = int(remaining_seconds) // 60
    secs = int(remaining_seconds) % 60
    countdown = font_cd.render(f"{mins:02d}:{secs:02d}", False, _HIGHLIGHT)
    _canvas.blit(countdown, (_W // 2 - countdown.get_width() // 2, _H // 2 - 20))
    hint = font_h.render(S["ui"]["activity_cancel_hint"], False, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))
    _present()


def render_collectables_gallery(collectables: list[str]) -> None:
    """Show all collectables: earned ones named, unearned ones shown as ???."""
    from collectables import ALL_COLLECTABLES
    S = get_strings()
    _save_snapshot()
    _draw_overlay_bg()
    font_t = _fonts[16]
    font_s = _fonts[8]
    title = font_t.render(S["ui"]["gallery_header"], False, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, 15))
    if not ALL_COLLECTABLES:
        empty = font_s.render(S["ui"]["gallery_empty"], False, _DIM_TEXT)
        _canvas.blit(empty, (_W // 2 - empty.get_width() // 2, _H // 2))
    else:
        items_per_row = 2
        row_h = 36
        start_y = 55
        col_w = _W // items_per_row
        for i, name in enumerate(ALL_COLLECTABLES):
            row = i // items_per_row
            col = i % items_per_row
            x = 8 + col * col_w
            y = start_y + row * row_h
            earned = name in collectables
            color = _TEXT_COLOR if earned else (60, 60, 60)
            display_name = name if earned else "???"
            surf = font_s.render(display_name, False, color)
            _canvas.blit(surf, (x, y))
    hint = font_s.render(S["ui"]["stats_close_hint"], False, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))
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
    S = get_strings()
    global _happy_until
    happy_ms = _config.get("animations", {}).get("happy_duration_ms", 2000)
    _happy_until = time.time() + happy_ms / 1000.0

    _draw_overlay_bg()
    font = _fonts[8]
    hint = _fonts[8]
    lines = _wrap_text(msg, font, _W - 40)
    line_h = font.get_height() + 4
    y = _H // 2 - len(lines) * line_h // 2
    for line in lines:
        surf = font.render(f'"{line}"', False, _TEXT_COLOR)
        _canvas.blit(surf, (_W // 2 - surf.get_width() // 2, y))
        y += line_h
    h = hint.render(S["ui"]["message_continue_hint"], False, _DIM_TEXT)
    _canvas.blit(h, (_W // 2 - h.get_width() // 2, _H - 50))
    _present()


def clear_screen() -> None:
    """No-op — pygame manages its own frame lifecycle."""
    pass


# ── icon-row helpers (called by input_handler) ────────────────────────────────

def set_selected_icon(idx: int) -> None:
    global _selected_icon
    _selected_icon = idx % 3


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
    if _canvas is None or _screen is None or _clock is None:
        raise RuntimeError(
            "display.init() must be called before any render function."
        )
    if _scale > 1:
        scaled = pygame.transform.scale(_canvas, (_W * _scale, _H * _scale))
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


def _draw_top_bar(state: EvaState, now: datetime) -> None:
    from weather import get_weather_label
    S = get_strings()
    font = _fonts[8]
    pygame.draw.rect(_canvas, _ICON_ROW_BG, (0, 0, _W, _TOP_BAR_H))
    if state.weather:
        w_surf = font.render(get_weather_label(state.weather), False, _TEXT_COLOR)
        _canvas.blit(w_surf, (8, (_TOP_BAR_H - w_surf.get_height()) // 2))
    time_str = now.strftime("%H:%M")
    t_surf = font.render(time_str, False, _TEXT_COLOR)
    _canvas.blit(t_surf, (_W - t_surf.get_width() - 8, (_TOP_BAR_H - t_surf.get_height()) // 2))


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
    dt       = _clock.get_time() / 1000.0 if _clock else 1.0 / 15
    fps      = _anim_fps_for(state_name)
    elapsed  = _anim_elapsed.get(state_name, 0.0) + dt
    dur      = 1.0 / fps
    frame    = _anim_frames.get(state_name, 0)
    while elapsed >= dur:
        elapsed -= dur
        frame   += 1
    _anim_elapsed[state_name] = elapsed
    frames = get_frames(_assets, state_name)
    num_frames = len(frames)
    _anim_frames[state_name] = frame % num_frames
    return _anim_frames[state_name]


def _draw_eva(state: EvaState) -> None:
    _draw_eva_sprite(_get_current_state_name(state))


def _draw_eva_sprite(state_name: str) -> None:
    frames = get_frames(_assets, state_name)
    idx    = _advance_frame(state_name)
    sprite = frames[idx]
    char_h = _H - 50 - _TOP_BAR_H
    rw, rh = sprite.get_size()
    scale  = min((char_h * 0.70) / rh, (_W * 0.70) / rw)
    sw     = max(1, int(rw * scale))
    sh     = max(1, int(rh * scale))
    scaled = pygame.transform.scale(sprite, (sw, sh))
    _canvas.blit(scaled, ((_W - sw) // 2, _TOP_BAR_H + (char_h - sh) // 2))


def _draw_icon_row() -> None:
    S = get_strings()
    iy = _H - 50
    pygame.draw.rect(_canvas, _ICON_ROW_BG, (0, iy, _W, 50))
    font = _fonts[8]
    icons = [
        ("icon_stats",   S["ui"]["icon_stats"],      _W // 6),
        ("icon_menu",    S["ui"]["icon_menu"],        _W // 2),
        ("icon_gallery", S["ui"]["icon_collection"], 5 * _W // 6),
    ]
    for i, (tex, label, cx) in enumerate(icons):
        selected = (i == _selected_icon)
        color    = _HIGHLIGHT if selected else (60, 60, 60)
        pygame.draw.rect(_canvas, color, (cx - 18, iy + 4, 36, 30), 2)
        frames = _assets.textures.get(tex)
        if frames and frames[0]:
            icon = pygame.transform.scale(frames[0], (26, 24))
            _canvas.blit(icon, (cx - 13, iy + 7))
        lbl = font.render(label, False, _HIGHLIGHT if selected else _DIM_TEXT)
        _canvas.blit(lbl, (cx - lbl.get_width() // 2, iy + 36))


def _draw_overlay_bg() -> None:
    overlay = pygame.Surface((_W, _H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, _OVERLAY_ALPHA))
    _canvas.blit(overlay, (0, 0))


def _draw_stat_row(label: str, value: float, y: int, color: tuple, font: pygame.font.Font) -> None:
    bar_x, bar_w, bar_h = 90, _W - 110, 11
    lbl = font.render(label, False, _TEXT_COLOR)
    _canvas.blit(lbl, (10, y))
    pygame.draw.rect(_canvas, (40, 40, 40), (bar_x, y + 3, bar_w, bar_h))
    filled = int(max(0.0, min(100.0, value)) / 100.0 * bar_w)
    if filled > 0:
        pygame.draw.rect(_canvas, color, (bar_x, y + 3, filled, bar_h))
    val = font.render(str(int(value)), False, _TEXT_COLOR)
    _canvas.blit(val, (_W - 4 - val.get_width(), y))


def _draw_menu_overlay(options: list[str], selected: int) -> None:
    S = get_strings()
    _draw_overlay_bg()
    font_t = _fonts[8]
    font_i = _fonts[8]
    font_h = _fonts[8]

    title = font_t.render(S["ui"]["menu_header"], False, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, 30))

    item = font_i.render(f"< {options[selected]} >", False, _HIGHLIGHT)
    _canvas.blit(item, (_W // 2 - item.get_width() // 2, _H // 2 - 20))

    hint = font_h.render(S["ui"]["menu_confirm_hint"], False, _DIM_TEXT)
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
