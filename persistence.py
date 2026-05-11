from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from eva import EvaState, LifeStage

DEFAULT_SAVE_PATH = Path.home() / ".evagotchi" / "save.json"


def save(state: EvaState, path: Path = DEFAULT_SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "hunger": state.hunger,
        "happiness": state.happiness,
        "energy": state.energy,
        "health": state.health,
        "life_stage": state.life_stage.value,
        "is_locked_out": state.is_locked_out,
        "first_boot_date": state.first_boot_date,
        "last_saved_at": datetime.now().isoformat(timespec="seconds"),
        "last_apology_at": state.last_apology_at,
    }
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load(path: Path = DEFAULT_SAVE_PATH) -> tuple[EvaState, datetime]:
    data = json.loads(path.read_text(encoding="utf-8"))
    state = EvaState(
        hunger=data["hunger"],
        happiness=data["happiness"],
        energy=data["energy"],
        health=data["health"],
        life_stage=LifeStage(data["life_stage"]),
        is_locked_out=data["is_locked_out"],
        first_boot_date=data["first_boot_date"],
        last_saved_at=data["last_saved_at"],
        last_apology_at=data.get("last_apology_at", ""),
    )
    last_saved = datetime.fromisoformat(data["last_saved_at"])
    return state, last_saved


def is_save_present(path: Path = DEFAULT_SAVE_PATH) -> bool:
    return path.exists()
