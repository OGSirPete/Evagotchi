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
    first_boot_date: str = ""
    last_saved_at: str = ""
    last_apology_at: str = ""
    weather: str = ""
    weather_date: str = ""
    active_task: str = ""
    active_task_end: str = ""
    active_task_rewards: dict = field(default_factory=dict)
    player_inventory: list = field(default_factory=list)
    player_collectables: list = field(default_factory=list)
    care_streak: int = 0
    last_streak_date: str = ""
    gifts_given_names: list = field(default_factory=list)
