from __future__ import annotations

"""Activity catalogue loading, lifecycle management, and reward application."""

import json
from datetime import datetime, timedelta
from pathlib import Path

from eva import EvaState

DATA_DIR = Path(__file__).parent / "data"


def load_activities() -> list[dict[str, object]]:
    return json.loads((DATA_DIR / "activities.json").read_text(encoding="utf-8"))


def get_available_activities(state: EvaState, now: datetime) -> list[dict[str, object]]:
    """Always-available activities plus today's weather-exclusive activity."""
    all_activities = load_activities()
    result = [a for a in all_activities if a.get("always", False)]
    weather_activity = next(
        (a for a in all_activities if a.get("weather") == state.weather),
        None,
    )
    if weather_activity:
        result.append(weather_activity)
    return result


def start_activity(state: EvaState, activity: dict[str, object], now: datetime) -> None:
    """Begin a timed activity. Sets active_task, active_task_end, active_task_rewards."""
    duration = timedelta(minutes=activity["duration_minutes"])
    state.active_task = activity["name"]
    state.active_task_end = (now + duration).isoformat(timespec="seconds")
    state.active_task_rewards = activity["rewards"].copy()


def check_activity_complete(state: EvaState, now: datetime) -> bool:
    """Return True and apply rewards if the active task has finished. Clears task state."""
    if not state.active_task or not state.active_task_end:
        return False
    end_time = datetime.fromisoformat(state.active_task_end)
    if now >= end_time:
        _apply_rewards(state, state.active_task_rewards)
        state.active_task = ""
        state.active_task_end = ""
        state.active_task_rewards = {}
        return True
    return False


def cancel_activity(state: EvaState) -> None:
    """Cancel the active task. No reward is applied."""
    state.active_task = ""
    state.active_task_end = ""
    state.active_task_rewards = {}


def get_task_remaining_seconds(state: EvaState, now: datetime) -> float:
    """Return seconds remaining until active_task_end, or 0.0 if no task."""
    if not state.active_task_end:
        return 0.0
    end_time = datetime.fromisoformat(state.active_task_end)
    return max(0.0, (end_time - now).total_seconds())


def _apply_rewards(state: EvaState, rewards: dict[str, int]) -> None:
    for stat, amount in rewards.items():
        current = getattr(state, stat, None)
        if current is not None:
            setattr(state, stat, max(0.0, min(100.0, current + amount)))
