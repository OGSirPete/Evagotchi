from __future__ import annotations

import pytest
from datetime import datetime
from eva import EvaState, LifeStage
from collectables import (
    apply_inventory, update_care_streak,
    award_activity_badge, check_milestones,
)


# --- apply_inventory ---

def test_uses_item_when_stat_below_trigger():
    state = EvaState(hygiene=20.0)
    state.player_inventory = ["Perfume"]
    used = apply_inventory(state)
    assert "Perfume" in used
    assert state.hygiene == pytest.approx(45.0)
    assert state.player_inventory == []


def test_does_not_use_item_when_stat_above_trigger():
    state = EvaState(hygiene=80.0)
    state.player_inventory = ["Perfume"]
    used = apply_inventory(state)
    assert used == []
    assert "Perfume" in state.player_inventory


def test_apply_inventory_caps_stat_at_100():
    state = EvaState(hygiene=10.0)
    state.player_inventory = ["Baño de burbujas"]
    apply_inventory(state)
    assert state.hygiene <= 100.0


def test_apply_inventory_removes_used_items():
    state = EvaState(energy=20.0)
    state.player_inventory = ["Bebida energética", "Perfume"]
    apply_inventory(state)
    assert "Bebida energética" not in state.player_inventory


def test_apply_inventory_empty():
    assert apply_inventory(EvaState()) == []


# --- update_care_streak ---

def test_streak_increments_on_new_day_healthy():
    state = EvaState(care_streak=0, last_streak_date="2026-05-13")
    update_care_streak(state, datetime(2026, 5, 14, 12, 0))
    assert state.care_streak == 1
    assert state.last_streak_date == "2026-05-14"


def test_streak_resets_when_locked_out():
    state = EvaState(care_streak=5, last_streak_date="2026-05-13", is_locked_out=True)
    update_care_streak(state, datetime(2026, 5, 14, 12, 0))
    assert state.care_streak == 0


def test_streak_resets_when_stats_low():
    state = EvaState(care_streak=3, last_streak_date="2026-05-13",
                     hunger=10.0, happiness=10.0)
    update_care_streak(state, datetime(2026, 5, 14, 12, 0))
    assert state.care_streak == 0


def test_streak_unchanged_same_day():
    state = EvaState(care_streak=3, last_streak_date="2026-05-14")
    update_care_streak(state, datetime(2026, 5, 14, 15, 0))
    assert state.care_streak == 3


def test_first_run_does_not_score():
    state = EvaState(care_streak=0, last_streak_date="")
    update_care_streak(state, datetime(2026, 5, 14, 12, 0))
    assert state.care_streak == 0
    assert state.last_streak_date == "2026-05-14"


# --- award_activity_badge ---

def test_award_badge_first_time():
    state = EvaState()
    result = award_activity_badge(state)
    assert result == "🏅 Activity Badge"
    assert "🏅 Activity Badge" in state.player_collectables


def test_award_badge_not_duplicated():
    state = EvaState()
    state.player_collectables = ["🏅 Activity Badge"]
    result = award_activity_badge(state)
    assert result is None
    assert state.player_collectables.count("🏅 Activity Badge") == 1


# --- check_milestones ---

def test_handwritten_note_at_streak_3():
    state = EvaState(care_streak=3, life_stage=LifeStage.TEEN)
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "💌 Handwritten Note" in earned
    assert "💌 Handwritten Note" in state.player_collectables


def test_ribbon_at_streak_7():
    state = EvaState(care_streak=7, life_stage=LifeStage.TEEN)
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "🎀 Ribbon" in earned


def test_gold_star_all_stats_80():
    state = EvaState(hunger=80.0, happiness=80.0, energy=80.0,
                     health=80.0, hygiene=80.0, life_stage=LifeStage.TEEN)
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "🌟 Gold Star" in earned


def test_gold_star_not_earned_below_80():
    state = EvaState(hunger=79.9, happiness=80.0, energy=80.0,
                     health=80.0, hygiene=80.0, life_stage=LifeStage.TEEN)
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "🌟 Gold Star" not in earned


def test_little_mirror_at_5_gifts():
    state = EvaState(life_stage=LifeStage.TEEN)
    state.gifts_given_names = ["A", "B", "C", "D", "E"]
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "🪞 Little Mirror" in earned


def test_birthday_cake_adult_stage():
    state = EvaState(life_stage=LifeStage.ADULT)
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "🎂 Birthday Cake Drawing" in earned


def test_crystal_all_stats_100():
    state = EvaState(hunger=100.0, happiness=100.0, energy=100.0,
                     health=100.0, hygiene=100.0, life_stage=LifeStage.TEEN)
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "💎 Crystal" in earned


def test_milestones_not_duplicated():
    state = EvaState(care_streak=3, life_stage=LifeStage.TEEN)
    state.player_collectables = ["💌 Handwritten Note"]
    earned = check_milestones(state, datetime(2026, 5, 14, 12, 0))
    assert "💌 Handwritten Note" not in earned
    assert state.player_collectables.count("💌 Handwritten Note") == 1
