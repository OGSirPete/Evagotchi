from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class LifeStage(Enum):
    BABY = "baby"
    TEEN = "teen"
    ADULT = "adult"


@dataclass
class EvaState:
    hunger: float = 100.0
    happiness: float = 100.0
    energy: float = 100.0
    health: float = 100.0
    hygiene: float = 100.0
    life_stage: LifeStage = LifeStage.BABY
    is_locked_out: bool = False
    first_boot_date: str = ""  # ISO date "YYYY-MM-DD"
    last_saved_at: str = ""  # ISO datetime "YYYY-MM-DDTHH:MM:SS"
    last_apology_at: str = ""  # ISO datetime, empty = never attempted
    weather: str = ""  # weather type key e.g. "sunny", "rainy"
    weather_date: str = ""  # ISO date "YYYY-MM-DD", empty = not yet rolled
    active_task: str = ""  # activity name, empty = no active task
    active_task_end: str = ""  # ISO datetime "YYYY-MM-DDTHH:MM:SS"
    active_task_rewards: dict[str, int] = field(default_factory=dict)
    player_inventory: list[str] = field(default_factory=list)
    player_collectables: list[str] = field(default_factory=list)
    care_streak: int = 0
    last_streak_date: str = ""  # ISO date "YYYY-MM-DD", empty = first run
    gifts_given_names: list[str] = field(default_factory=list)
