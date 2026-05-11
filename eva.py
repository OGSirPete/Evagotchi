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
    life_stage: LifeStage = LifeStage.BABY
    is_locked_out: bool = False
    first_boot_date: str = ""   # ISO date "YYYY-MM-DD"
    last_saved_at: str = ""     # ISO datetime "YYYY-MM-DDTHH:MM:SS"
    last_apology_at: str = ""   # ISO datetime, empty = never attempted
