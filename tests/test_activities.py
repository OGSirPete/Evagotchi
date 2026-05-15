import pytest
from datetime import datetime, timedelta
from eva import EvaState
from activities import (
    get_available_activities, start_activity, check_activity_complete,
    cancel_activity, get_task_remaining_seconds,
)

_SPORT = {"name": "Sport", "key": "sport", "duration_minutes": 60,
          "always": True, "rewards": {"health": 15, "hygiene": -10}}
_PARK  = {"name": "Go to the park", "key": "park", "duration_minutes": 45,
          "always": False, "weather": "sunny", "rewards": {"happiness": 20, "health": 10}}
_NOW   = datetime(2026, 5, 14, 12, 0)


def test_always_activities_included():
    state = EvaState(weather="")
    result = get_available_activities(state, _NOW)
    names = [a["name"] for a in result]
    assert "Sport" in names
    assert "Skincare" in names
    assert "Studying" in names
    assert "Nap" in names


def test_weather_exclusive_included_when_matching():
    state = EvaState(weather="sunny")
    names = [a["name"] for a in get_available_activities(state, _NOW)]
    assert "Go to the park" in names


def test_weather_exclusive_excluded_when_not_matching():
    state = EvaState(weather="rainy")
    names = [a["name"] for a in get_available_activities(state, _NOW)]
    assert "Go to the park" not in names


def test_start_activity_sets_fields():
    state = EvaState()
    start_activity(state, _SPORT, _NOW)
    assert state.active_task == "Sport"
    assert state.active_task_end == "2026-05-14T13:00:00"
    assert state.active_task_rewards == {"health": 15, "hygiene": -10}


def test_check_complete_returns_false_before_done():
    state = EvaState()
    start_activity(state, _SPORT, _NOW)
    assert check_activity_complete(state, _NOW + timedelta(minutes=30)) is False


def test_check_complete_applies_rewards():
    state = EvaState(health=50.0, hygiene=80.0)
    start_activity(state, _SPORT, _NOW)
    assert check_activity_complete(state, _NOW + timedelta(hours=2)) is True
    assert state.health == pytest.approx(65.0)
    assert state.hygiene == pytest.approx(70.0)


def test_check_complete_clears_task_fields():
    state = EvaState()
    start_activity(state, _SPORT, _NOW)
    check_activity_complete(state, _NOW + timedelta(hours=2))
    assert state.active_task == ""
    assert state.active_task_end == ""
    assert state.active_task_rewards == {}


def test_cancel_clears_fields_without_reward():
    state = EvaState(health=50.0)
    start_activity(state, _SPORT, _NOW)
    cancel_activity(state)
    assert state.active_task == ""
    assert state.health == pytest.approx(50.0)


def test_remaining_seconds_correct():
    state = EvaState()
    start_activity(state, _SPORT, _NOW)
    remaining = get_task_remaining_seconds(state, _NOW + timedelta(minutes=20))
    assert remaining == pytest.approx(40 * 60, abs=1.0)


def test_remaining_returns_zero_with_no_task():
    assert get_task_remaining_seconds(EvaState(), _NOW) == 0.0


def test_rewards_capped_at_100():
    state = EvaState(health=95.0)
    start_activity(state, _SPORT, _NOW)
    check_activity_complete(state, _NOW + timedelta(hours=2))
    assert state.health == 100.0


def test_hygiene_reward_floored_at_0():
    state = EvaState(hygiene=5.0)
    start_activity(state, _SPORT, _NOW)
    check_activity_complete(state, _NOW + timedelta(hours=2))
    assert state.hygiene == 0.0


def test_check_complete_false_with_no_task():
    assert check_activity_complete(EvaState(), _NOW) is False


def test_offline_completion_detected_on_boot():
    """Simulates returning to the game after the task already finished."""
    state = EvaState(health=50.0, hygiene=80.0)
    start_activity(state, _SPORT, _NOW)
    later = _NOW + timedelta(hours=3)
    assert check_activity_complete(state, later) is True
    assert state.health == pytest.approx(65.0)
