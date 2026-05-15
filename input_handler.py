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
    Returns 'stats', 'menu', or 'gallery'.
    """
    from display import set_selected_icon, get_selected_icon, redraw_icon_row
    while True:
        btn = _wait_for_button()
        if btn == "left":
            set_selected_icon((get_selected_icon() - 1) % 3)
            play_sfx(_assets, "button_nav")
            redraw_icon_row()
        elif btn == "right":
            set_selected_icon((get_selected_icon() + 1) % 3)
            play_sfx(_assets, "button_nav")
            redraw_icon_row()
        elif btn == "select":
            play_sfx(_assets, "button_select")
            idx = get_selected_icon()
            if idx == 0:
                return "stats"
            if idx == 1:
                return "menu"
            return "gallery"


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


def poll_button(timeout_ms: int = 1000) -> str | None:
    """Return the first button pressed within *timeout_ms* milliseconds, or None on timeout."""
    if _config.get("hardware") == "pi":
        return _poll_gpio(timeout_ms)
    return _poll_keyboard(timeout_ms)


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
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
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


def _poll_keyboard(timeout_ms: int) -> str | None:
    deadline = pygame.time.get_ticks() + timeout_ms
    while pygame.time.get_ticks() < deadline:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:                    return "left"
                if event.key == pygame.K_RIGHT:                   return "right"
                if event.key in (pygame.K_RETURN, pygame.K_SPACE): return "select"
        pygame.time.wait(16)
    return None


def _poll_gpio(timeout_ms: int) -> str | None:
    deadline = pygame.time.get_ticks() + timeout_ms
    while pygame.time.get_ticks() < deadline:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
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
    return None
