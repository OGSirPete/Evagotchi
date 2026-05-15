from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

from eva import EvaState
from events import is_sleeping
from strings import get_strings

DATA_DIR = Path(__file__).parent / "data"
APOLOGY_COOLDOWN_SECONDS = 60


def load_foods() -> list[dict]:
    return json.loads((DATA_DIR / "foods.json").read_text(encoding="utf-8"))


def load_gifts() -> list[dict]:
    return json.loads((DATA_DIR / "gifts.json").read_text(encoding="utf-8"))


def load_traits() -> dict:
    return json.loads((DATA_DIR / "traits.json").read_text(encoding="utf-8"))


def load_trivia() -> list[dict]:
    return json.loads((DATA_DIR / "trivia.json").read_text(encoding="utf-8"))


def feed(state: EvaState, food: dict, traits: dict) -> None:
    bonus = traits.get("food_preferences", {}).get(food["name"], 0)
    state.hunger = min(100.0, state.hunger + food["hunger_restore"])
    state.happiness = max(0.0, min(100.0, state.happiness + food.get("happiness_modifier", 0) + bonus))
    state.health = max(0.0, min(100.0, state.health + food.get("health_modifier", 0)))


def give_gift(state: EvaState, gift: dict, traits: dict) -> None:
    bonus = traits.get("gift_preferences", {}).get(gift["name"], 0)
    happiness_boost = gift.get("happiness_boost", 0) + bonus
    if happiness_boost:
        state.happiness = max(0.0, min(100.0, state.happiness + happiness_boost))
    health_boost = gift.get("health_boost", 0)
    if health_boost:
        state.health = max(0.0, min(100.0, state.health + health_boost))
    if "effect" in gift:
        state.player_inventory.append(gift["name"])
    if gift["name"] not in state.gifts_given_names:
        state.gifts_given_names.append(gift["name"])


def apply_minigame_result(state: EvaState, won: bool) -> None:
    if won:
        state.happiness = min(100.0, state.happiness + 15)
        state.energy = min(100.0, state.energy + 5)
    else:
        state.happiness = min(100.0, state.happiness + 5)


def apologize(state: EvaState, now: datetime) -> tuple[EvaState, str]:
    S = get_strings()
    if not state.is_locked_out:
        return state, S["responses"]["apology_not_upset"]

    if state.last_apology_at:
        elapsed = (now - datetime.fromisoformat(state.last_apology_at)).total_seconds()
        if elapsed < APOLOGY_COOLDOWN_SECONDS:
            remaining = math.ceil(APOLOGY_COOLDOWN_SECONDS - elapsed)
            return state, S["responses"]["apology_cooldown"].format(remaining=remaining)

    state.last_apology_at = now.isoformat(timespec="seconds")
    state.is_locked_out = False
    state.health = 20.0
    return state, "accepted"


def get_available_actions(state: EvaState, now: datetime) -> list[str]:
    S = get_strings()
    if is_sleeping(now):
        return []
    if state.is_locked_out:
        return [S["actions"]["apologize"]]
    if state.active_task:
        return [S["actions"]["cancel_activity"]]
    return [
        S["actions"]["feed"],
        S["actions"]["play"],
        S["actions"]["sleep"],
        S["actions"]["gift"],
        S["actions"]["activities"],
    ]
