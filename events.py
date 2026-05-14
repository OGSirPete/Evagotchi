from __future__ import annotations

from datetime import datetime, date

from eva import EvaState, LifeStage

# Decay rates (units per second)
_HUNGER_DECAY_PS   = 100.0 / (4 * 3600)      # zero in 4 h
_HAPPINESS_DECAY_PS = 100.0 / (6 * 3600)     # zero in 6 h
_ENERGY_DECAY_PS   = 100.0 / (10 * 3600)     # zero in 10 waking h
_ENERGY_RECHARGE_PS = 100.0 / (10 * 3600)    # full in 10 h sleep
_HYGIENE_DECAY_PS  = 100.0 / (8 * 3600)      # zero in 8 waking h
_HEALTH_DECAY_PS   = 1.0 / 60                # -1 per minute per zero stat

SLEEP_START = 22   # 10 PM
SLEEP_END = 8      # 8 AM


def is_sleeping(now: datetime) -> bool:
    return now.hour >= SLEEP_START or now.hour < SLEEP_END


def get_life_stage(first_boot_date: str, now: datetime) -> LifeStage:
    first = date.fromisoformat(first_boot_date)
    days = (now.date() - first).days
    if days <= 2:
        return LifeStage.BABY
    if days <= 9:
        return LifeStage.TEEN
    return LifeStage.ADULT


def apply_decay(state: EvaState, elapsed_seconds: float, sleeping: bool) -> None:
    """Mutates state in-place based on elapsed real seconds."""
    elapsed_seconds = max(0.0, elapsed_seconds)
    if sleeping:
        state.energy = min(100.0, state.energy + _ENERGY_RECHARGE_PS * elapsed_seconds)
        return

    mult = 0.5 if state.life_stage == LifeStage.BABY else 1.0

    # hygiene < 20 accelerates happiness decay by 1.5x
    hygiene_mult = 1.5 if state.hygiene < 20.0 else 1.0

    state.hunger    = max(0.0, state.hunger    - _HUNGER_DECAY_PS   * mult * elapsed_seconds)
    state.happiness = max(0.0, state.happiness - _HAPPINESS_DECAY_PS * mult * hygiene_mult * elapsed_seconds)
    state.energy    = max(0.0, state.energy    - _ENERGY_DECAY_PS   * mult * elapsed_seconds)
    state.hygiene   = max(0.0, state.hygiene   - _HYGIENE_DECAY_PS  * mult * elapsed_seconds)

    # hygiene is intentionally excluded — it damages health indirectly via the
    # happiness multiplier path (hygiene→0 → happiness decays 1.5× faster → health decays)
    zero_count = (
        (1 if state.hunger    == 0.0 else 0)
        + (1 if state.happiness == 0.0 else 0)
        + (1 if state.energy    == 0.0 else 0)
    )
    if zero_count > 0:
        state.health = max(0.0, state.health - _HEALTH_DECAY_PS * mult * zero_count * elapsed_seconds)

    if state.health <= 0.0 and not state.is_locked_out:
        state.is_locked_out = True
