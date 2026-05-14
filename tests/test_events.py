import pytest
from datetime import datetime, date

from eva import EvaState, LifeStage
from events import is_sleeping, get_life_stage, apply_decay


# --- Sleep window ---

def test_is_sleeping_at_midnight():
    assert is_sleeping(datetime(2024, 1, 1, 0, 0)) is True


def test_is_sleeping_at_11pm():
    assert is_sleeping(datetime(2024, 1, 1, 23, 0)) is True


def test_is_sleeping_at_7am():
    assert is_sleeping(datetime(2024, 1, 1, 7, 59)) is True


def test_is_not_sleeping_at_8am():
    assert is_sleeping(datetime(2024, 1, 1, 8, 0)) is False


def test_is_not_sleeping_at_noon():
    assert is_sleeping(datetime(2024, 1, 1, 12, 0)) is False


def test_is_not_sleeping_at_9pm():
    assert is_sleeping(datetime(2024, 1, 1, 21, 59)) is False


# --- Life stage progression ---

def test_life_stage_baby_on_day_0():
    first = date(2024, 1, 1).isoformat()
    assert get_life_stage(first, datetime(2024, 1, 1, 12, 0)) == LifeStage.BABY


def test_life_stage_baby_on_day_2():
    first = date(2024, 1, 1).isoformat()
    assert get_life_stage(first, datetime(2024, 1, 3, 12, 0)) == LifeStage.BABY


def test_life_stage_teen_on_day_3():
    first = date(2024, 1, 1).isoformat()
    assert get_life_stage(first, datetime(2024, 1, 4, 12, 0)) == LifeStage.TEEN


def test_life_stage_teen_on_day_9():
    first = date(2024, 1, 1).isoformat()
    assert get_life_stage(first, datetime(2024, 1, 10, 12, 0)) == LifeStage.TEEN


def test_life_stage_adult_on_day_10():
    first = date(2024, 1, 1).isoformat()
    assert get_life_stage(first, datetime(2024, 1, 11, 12, 0)) == LifeStage.ADULT


# --- Stat decay ---

def test_decay_reduces_hunger_over_one_hour():
    state = EvaState(hunger=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 3600, sleeping=False)
    assert state.hunger < 100.0
    assert state.hunger > 0.0


def test_full_4_hours_zeroes_hunger():
    state = EvaState(hunger=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 4 * 3600, sleeping=False)
    assert state.hunger == pytest.approx(0.0, abs=0.1)


def test_full_6_hours_zeroes_happiness():
    state = EvaState(happiness=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 6 * 3600, sleeping=False)
    assert state.happiness == pytest.approx(0.0, abs=0.1)


def test_full_10_hours_zeroes_energy():
    state = EvaState(energy=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 10 * 3600, sleeping=False)
    assert state.energy == pytest.approx(0.0, abs=0.1)


def test_stats_never_go_below_zero():
    state = EvaState(hunger=0.0, happiness=0.0, energy=0.0, hygiene=0.0)
    apply_decay(state, 99999, sleeping=False)
    assert state.hunger == 0.0
    assert state.happiness == 0.0
    assert state.energy == 0.0
    assert state.hygiene == 0.0


def test_no_hunger_decay_during_sleep():
    state = EvaState(hunger=50.0)
    apply_decay(state, 3600, sleeping=True)
    assert state.hunger == 50.0


def test_energy_recharges_during_sleep():
    state = EvaState(energy=0.0)
    apply_decay(state, 10 * 3600, sleeping=True)
    assert state.energy == pytest.approx(100.0, abs=0.1)


def test_health_decays_when_hunger_zero():
    state = EvaState(hunger=0.0, health=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 60, sleeping=False)
    assert state.health < 100.0


def test_health_decays_faster_with_two_zero_stats():
    state_one = EvaState(hunger=0.0, energy=100.0, health=100.0, life_stage=LifeStage.TEEN)
    state_two = EvaState(hunger=0.0, energy=0.0, health=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state_one, 60, sleeping=False)
    apply_decay(state_two, 60, sleeping=False)
    assert state_two.health < state_one.health


def test_lockout_triggered_when_health_reaches_zero():
    state = EvaState(hunger=0.0, health=1.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 300, sleeping=False)
    assert state.is_locked_out is True


def test_baby_decays_slower_than_teen():
    state_baby = EvaState(hunger=100.0, life_stage=LifeStage.BABY)
    state_teen = EvaState(hunger=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state_baby, 3600, sleeping=False)
    apply_decay(state_teen, 3600, sleeping=False)
    assert state_baby.hunger > state_teen.hunger


def test_no_health_decay_during_sleep():
    state = EvaState(hunger=0.0, health=50.0)
    apply_decay(state, 3600, sleeping=True)
    assert state.health == 50.0


def test_health_decays_when_happiness_zero():
    state = EvaState(happiness=0.0, health=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 60, sleeping=False)
    assert state.health < 100.0


def test_baby_health_decays_slower_than_teen():
    state_baby = EvaState(hunger=0.0, health=100.0, life_stage=LifeStage.BABY)
    state_teen = EvaState(hunger=0.0, health=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state_baby, 60, sleeping=False)
    apply_decay(state_teen, 60, sleeping=False)
    assert state_baby.health > state_teen.health


def test_life_stage_update_affects_decay():
    from datetime import date
    state = EvaState(hunger=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 3600, sleeping=False)
    assert state.hunger < 100.0


def test_is_sleeping_at_10pm():
    assert is_sleeping(datetime(2024, 1, 1, 22, 0)) is True


def test_zero_elapsed_is_noop():
    state = EvaState(hunger=75.0, happiness=80.0, energy=90.0, hygiene=85.0)
    apply_decay(state, 0, sleeping=False)
    assert state.hunger == 75.0
    assert state.happiness == 80.0
    assert state.energy == 90.0
    assert state.hygiene == pytest.approx(85.0)


def test_adult_decays_at_full_rate():
    state_adult = EvaState(hunger=100.0, life_stage=LifeStage.ADULT)
    state_teen = EvaState(hunger=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state_adult, 3600, sleeping=False)
    apply_decay(state_teen, 3600, sleeping=False)
    assert state_adult.hunger == pytest.approx(state_teen.hunger, abs=0.01)


def test_negative_elapsed_is_noop():
    state = EvaState(hunger=50.0, happiness=50.0, energy=50.0, hygiene=60.0)
    apply_decay(state, -100, sleeping=False)
    assert state.hunger == 50.0
    assert state.happiness == 50.0
    assert state.energy == 50.0
    assert state.hygiene == pytest.approx(60.0)


def test_full_8_hours_zeroes_hygiene():
    state = EvaState(hygiene=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 8 * 3600, sleeping=False)
    assert state.hygiene == pytest.approx(0.0, abs=0.1)


def test_hygiene_does_not_decay_during_sleep():
    state = EvaState(hygiene=80.0)
    apply_decay(state, 3600, sleeping=True)
    assert state.hygiene == 80.0


def test_hygiene_never_goes_below_zero():
    state = EvaState(hygiene=0.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 99999, sleeping=False)
    assert state.hygiene == 0.0


def test_low_hygiene_accelerates_happiness_decay():
    state_clean = EvaState(happiness=100.0, hygiene=100.0, life_stage=LifeStage.TEEN)
    state_dirty = EvaState(happiness=100.0, hygiene=10.0, life_stage=LifeStage.TEEN)
    apply_decay(state_clean, 3600, sleeping=False)
    apply_decay(state_dirty, 3600, sleeping=False)
    assert state_dirty.happiness < state_clean.happiness


def test_hygiene_above_threshold_does_not_affect_happiness():
    state_normal = EvaState(happiness=100.0, hygiene=20.0, life_stage=LifeStage.TEEN)
    state_clean  = EvaState(happiness=100.0, hygiene=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state_normal, 3600, sleeping=False)
    apply_decay(state_clean,  3600, sleeping=False)
    assert state_normal.happiness == pytest.approx(state_clean.happiness, abs=0.1)


def test_baby_hygiene_decays_slower():
    state_baby = EvaState(hygiene=100.0, life_stage=LifeStage.BABY)
    state_teen = EvaState(hygiene=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state_baby, 3600, sleeping=False)
    apply_decay(state_teen, 3600, sleeping=False)
    assert state_baby.hygiene > state_teen.hygiene


def test_zero_hygiene_does_not_directly_decay_health():
    """Hygiene=0 alone must not trigger health decay; only the indirect path via happiness."""
    state = EvaState(hygiene=0.0, hunger=100.0, happiness=100.0, energy=100.0,
                     health=100.0, life_stage=LifeStage.TEEN)
    apply_decay(state, 60, sleeping=False)
    assert state.health == 100.0


def test_low_hygiene_happiness_penalty_is_1_5x():
    """The dirty-hygiene happiness decay must be exactly 1.5x the clean rate."""
    state_clean = EvaState(happiness=100.0, hygiene=100.0, life_stage=LifeStage.TEEN)
    state_dirty = EvaState(happiness=100.0, hygiene=10.0, life_stage=LifeStage.TEEN)
    apply_decay(state_clean, 3600, sleeping=False)
    apply_decay(state_dirty, 3600, sleeping=False)
    clean_loss = 100.0 - state_clean.happiness
    dirty_loss = 100.0 - state_dirty.happiness
    assert dirty_loss == pytest.approx(clean_loss * 1.5, rel=0.001)
