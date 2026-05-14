from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from eva import EvaState, LifeStage

DEFAULT_SAVE_PATH = Path.home() / ".evagotchi" / "save.json"


class SaveFileError(Exception):
    """Raised when a save file cannot be loaded; wraps the underlying cause."""


def save(state: EvaState, path: Path = DEFAULT_SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "hunger": state.hunger,
        "happiness": state.happiness,
        "energy": state.energy,
        "health": state.health,
        "hygiene": state.hygiene,
        "life_stage": state.life_stage.value,
        "is_locked_out": state.is_locked_out,
        "first_boot_date": state.first_boot_date,
        "last_saved_at": datetime.now().isoformat(timespec="seconds"),
        "last_apology_at": state.last_apology_at,
        "weather": state.weather,
        "weather_date": state.weather_date,
        "active_task": state.active_task,
        "active_task_end": state.active_task_end,
        "active_task_rewards": state.active_task_rewards,
        "player_inventory": state.player_inventory,
        "player_collectables": state.player_collectables,
        "care_streak": state.care_streak,
        "last_streak_date": state.last_streak_date,
        "gifts_given_names": state.gifts_given_names,
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load(path: Path = DEFAULT_SAVE_PATH) -> tuple[EvaState, datetime]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise SaveFileError(f"No save file at {path}") from e
    except json.JSONDecodeError as e:
        raise SaveFileError(f"Save file is corrupt: {path}") from e
    try:
        last_saved_raw = data["last_saved_at"]
        state = EvaState(
            hunger=data["hunger"],
            happiness=data["happiness"],
            energy=data["energy"],
            health=data["health"],
            hygiene=data.get("hygiene", 100.0),
            life_stage=LifeStage(data["life_stage"]),
            is_locked_out=data["is_locked_out"],
            first_boot_date=data["first_boot_date"],
            last_saved_at=last_saved_raw,
            last_apology_at=data.get("last_apology_at", ""),
            weather=data.get("weather", ""),
            weather_date=data.get("weather_date", ""),
            active_task=data.get("active_task", ""),
            active_task_end=data.get("active_task_end", ""),
            active_task_rewards=data.get("active_task_rewards", {}),
            player_inventory=data.get("player_inventory", []),
            player_collectables=data.get("player_collectables", []),
            care_streak=data.get("care_streak", 0),
            last_streak_date=data.get("last_streak_date", ""),
            gifts_given_names=data.get("gifts_given_names", []),
        )
        last_saved = datetime.fromisoformat(last_saved_raw)
    except (KeyError, ValueError) as e:
        raise SaveFileError(f"Save file has unexpected schema: {e}") from e
    return state, last_saved


def is_save_present(path: Path = DEFAULT_SAVE_PATH) -> bool:
    return path.exists()
