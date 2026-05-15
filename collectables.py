from __future__ import annotations

"""Inventory auto-use, care streak tracking, activity badges, and milestone collectables."""

from datetime import datetime

from eva import EvaState, LifeStage

ALL_COLLECTABLES = [
    "💌 Handwritten Note",
    "🎀 Ribbon",
    "🌟 Gold Star",
    "🏅 Activity Badge",
    "🪞 Little Mirror",
    "🎂 Birthday Cake Drawing",
    "💎 Crystal",
]

_CARE_STATS: tuple[str, ...] = ("hunger", "happiness", "energy", "health", "hygiene")


def apply_inventory(state: EvaState) -> list[str]:
    """Auto-use inventory items whose trigger stat is below threshold.

    Returns list of item names that were consumed.
    """
    # Local import: avoids circular dependency if actions ever imports collectables at module level
    from actions import load_gifts
    gifts_by_name = {g["name"]: g for g in load_gifts() if "effect" in g}
    used: list[str] = []
    remaining: list[str] = []
    for item_name in state.player_inventory:
        gift = gifts_by_name.get(item_name)
        if gift:
            effect = gift["effect"]
            stat_val = getattr(state, effect["stat"], 100.0)
            if stat_val < effect["trigger_below"]:
                setattr(
                    state,
                    effect["stat"],
                    max(0.0, min(100.0, stat_val + effect["amount"])),
                )
                used.append(item_name)
            else:
                remaining.append(item_name)
        else:
            remaining.append(item_name)
    state.player_inventory = remaining
    return used


def update_care_streak(state: EvaState, now: datetime) -> None:
    """Increment or reset care_streak when the calendar date changes.

    Only acts once per real day. Call on every game tick.
    """
    today = now.date().isoformat()
    if state.last_streak_date == today:
        return
    prev_date = state.last_streak_date
    state.last_streak_date = today
    if not prev_date:
        return  # First run — just record the date
    if state.is_locked_out:
        state.care_streak = 0
    elif all(getattr(state, s) >= 50.0 for s in _CARE_STATS):
        state.care_streak += 1
    else:
        state.care_streak = 0


def award_activity_badge(state: EvaState) -> str | None:
    """Award 🏅 Activity Badge the first time an activity completes.

    Returns the name if awarded, else None.
    """
    name = "🏅 Activity Badge"
    if name not in state.player_collectables:
        state.player_collectables.append(name)
        return name
    return None


def check_milestones(state: EvaState) -> list[str]:
    """Check all milestone conditions. Award and return any newly earned collectables."""
    earned: list[str] = []

    def award(name: str) -> None:
        if name not in state.player_collectables:
            state.player_collectables.append(name)
            earned.append(name)

    if state.care_streak >= 3:
        award("💌 Handwritten Note")
    if state.care_streak >= 7:
        award("🎀 Ribbon")
    if all(getattr(state, s) >= 80.0 for s in _CARE_STATS):
        award("🌟 Gold Star")
    if len(state.gifts_given_names) >= 5:
        award("🪞 Little Mirror")
    if state.life_stage == LifeStage.ADULT:
        award("🎂 Birthday Cake Drawing")
    if all(getattr(state, s) >= 100.0 for s in _CARE_STATS):
        award("💎 Crystal")

    return earned
