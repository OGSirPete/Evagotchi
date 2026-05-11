from eva import EvaState, LifeStage


def test_default_state_full_stats():
    state = EvaState()
    assert state.hunger == 100.0
    assert state.happiness == 100.0
    assert state.energy == 100.0
    assert state.health == 100.0


def test_default_life_stage_is_baby():
    state = EvaState()
    assert state.life_stage == LifeStage.BABY


def test_default_not_locked_out():
    state = EvaState()
    assert state.is_locked_out is False


def test_custom_stats():
    state = EvaState(hunger=42.0, happiness=77.0)
    assert state.hunger == 42.0
    assert state.happiness == 77.0


def test_life_stage_enum_values():
    assert LifeStage.BABY.value == "baby"
    assert LifeStage.TEEN.value == "teen"
    assert LifeStage.ADULT.value == "adult"
