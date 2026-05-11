from datetime import datetime, timedelta

import pytest
from eva import EvaState, LifeStage
from actions import feed, give_gift, apply_minigame_result, apologize, get_available_actions


# --- Feed ---

def test_feed_restores_hunger():
    state = EvaState(hunger=50.0)
    food = {"name": "Pizza", "hunger_restore": 20, "happiness_modifier": 0, "health_modifier": 0}
    feed(state, food, {})
    assert state.hunger == 70.0


def test_feed_applies_preference_bonus():
    state = EvaState(happiness=50.0, hunger=50.0)
    food = {"name": "Strawberry", "hunger_restore": 20, "happiness_modifier": 5, "health_modifier": 0}
    traits = {"food_preferences": {"Strawberry": 10}}
    feed(state, food, traits)
    assert state.happiness == 65.0  # 50 + 5 + 10


def test_feed_caps_hunger_at_100():
    state = EvaState(hunger=90.0)
    food = {"name": "Pizza", "hunger_restore": 50, "happiness_modifier": 0, "health_modifier": 0}
    feed(state, food, {})
    assert state.hunger == 100.0


def test_feed_applies_health_modifier():
    state = EvaState(health=80.0, hunger=50.0)
    food = {"name": "Salad", "hunger_restore": 15, "happiness_modifier": 0, "health_modifier": 5}
    feed(state, food, {})
    assert state.health == 85.0


# --- Give gift ---

def test_give_gift_boosts_happiness():
    state = EvaState(happiness=50.0)
    gift = {"name": "Flowers", "happiness_boost": 20}
    give_gift(state, gift, {})
    assert state.happiness == 70.0


def test_give_gift_applies_preference_bonus():
    state = EvaState(happiness=50.0)
    gift = {"name": "Plushie", "happiness_boost": 25}
    traits = {"gift_preferences": {"Plushie": 5}}
    give_gift(state, gift, traits)
    assert state.happiness == 80.0


def test_give_gift_caps_happiness_at_100():
    state = EvaState(happiness=95.0)
    gift = {"name": "Plushie", "happiness_boost": 25}
    give_gift(state, gift, {})
    assert state.happiness == 100.0


# --- Mini-game results ---

def test_minigame_win_boosts_happiness_and_energy():
    state = EvaState(happiness=50.0, energy=50.0)
    apply_minigame_result(state, won=True)
    assert state.happiness == 65.0
    assert state.energy == 55.0


def test_minigame_loss_small_happiness_boost_no_energy():
    state = EvaState(happiness=50.0, energy=50.0)
    apply_minigame_result(state, won=False)
    assert state.happiness == 55.0
    assert state.energy == 50.0


def test_minigame_result_caps_at_100():
    state = EvaState(happiness=95.0, energy=99.0)
    apply_minigame_result(state, won=True)
    assert state.happiness == 100.0
    assert state.energy == 100.0


# --- Apologize ---

def test_apologize_not_available_when_not_locked():
    state = EvaState(is_locked_out=False)
    _, msg = apologize(state, datetime(2024, 1, 1, 12, 0))
    assert "isn't upset" in msg
    assert state.is_locked_out is False


def test_apologize_clears_lockout():
    state = EvaState(is_locked_out=True, health=0.0)
    new_state, msg = apologize(state, datetime(2024, 1, 1, 12, 0))
    assert new_state.is_locked_out is False
    assert new_state.health == 20.0
    assert msg == "accepted"


def test_apologize_cooldown_blocks_spam():
    state = EvaState(is_locked_out=True, health=0.0)
    now = datetime(2024, 1, 1, 12, 0)
    apologize(state, now)                          # first apology accepted
    state.is_locked_out = True                     # manually re-lock for test
    state.health = 0.0
    too_soon = now + timedelta(seconds=30)
    _, msg = apologize(state, too_soon)
    assert "30s" in msg


# --- Available actions ---

def test_no_actions_while_sleeping():
    state = EvaState()
    sleeping_time = datetime(2024, 1, 1, 23, 0)
    actions = get_available_actions(state, sleeping_time)
    assert actions == []


def test_only_apologize_when_locked_out():
    from datetime import datetime
    state = EvaState(is_locked_out=True)
    waking_time = datetime(2024, 1, 1, 12, 0)
    actions = get_available_actions(state, waking_time)
    assert actions == ["Apologize"]


def test_full_action_list_when_normal():
    from datetime import datetime
    state = EvaState()
    waking_time = datetime(2024, 1, 1, 12, 0)
    actions = get_available_actions(state, waking_time)
    assert "Feed" in actions
    assert "Play mini-game" in actions
    assert "Put to sleep" in actions
    assert "Give gift" in actions


def test_feed_negative_happiness_modifier_floors_at_zero():
    state = EvaState(happiness=3.0, hunger=50.0)
    food = {"name": "Salad", "hunger_restore": 15, "happiness_modifier": -5, "health_modifier": 0}
    feed(state, food, {})
    assert state.happiness == 0.0


def test_feed_negative_health_modifier_floors_at_zero():
    state = EvaState(health=1.0, hunger=50.0)
    food = {"name": "Pizza", "hunger_restore": 40, "happiness_modifier": 0, "health_modifier": -2}
    feed(state, food, {})
    assert state.health == 0.0


def test_apologize_accepted_after_cooldown_expires():
    state = EvaState(is_locked_out=True, health=0.0)
    now = datetime(2024, 1, 1, 12, 0)
    apologize(state, now)
    state.is_locked_out = True
    state.health = 0.0
    after_cooldown = now + timedelta(seconds=61)
    new_state, msg = apologize(state, after_cooldown)
    assert msg == "accepted"
    assert new_state.is_locked_out is False


import pytest as _pytest
@_pytest.mark.parametrize("hour,expected_empty", [
    (22, True),
    (21, False),
    (7, True),
    (8, False),
])
def test_available_actions_sleep_boundaries(hour, expected_empty):
    state = EvaState()
    t = datetime(2024, 1, 1, hour, 0)
    result = get_available_actions(state, t)
    assert (result == []) == expected_empty
