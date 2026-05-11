from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

from eva import EvaState
from events import is_sleeping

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
    state.happiness = max(0.0, min(100.0, state.happiness + gift["happiness_boost"] + bonus))


def apply_minigame_result(state: EvaState, won: bool) -> None:
    if won:
        state.happiness = min(100.0, state.happiness + 15)
        state.energy = min(100.0, state.energy + 5)
    else:
        state.happiness = min(100.0, state.happiness + 5)


def apologize(state: EvaState, now: datetime) -> tuple[EvaState, str]:
    if not state.is_locked_out:
        return state, "Eva isn't upset right now."

    if state.last_apology_at:
        elapsed = (now - datetime.fromisoformat(state.last_apology_at)).total_seconds()
        if elapsed < APOLOGY_COOLDOWN_SECONDS:
            remaining = math.ceil(APOLOGY_COOLDOWN_SECONDS - elapsed)
            return state, f"Eva needs {remaining}s before she's ready to hear it."

    state.last_apology_at = now.isoformat(timespec="seconds")
    state.is_locked_out = False
    state.health = 20.0
    return state, "accepted"


def get_available_actions(state: EvaState, now: datetime) -> list[str]:
    if is_sleeping(now):
        return []
    if state.is_locked_out:
        return ["Apologize"]
    return ["Feed", "Play mini-game", "Put to sleep", "Give gift"]
