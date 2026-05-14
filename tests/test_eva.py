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


def test_default_hygiene():
    state = EvaState()
    assert state.hygiene == 100.0


def test_default_weather_fields_empty():
    state = EvaState()
    assert state.weather == ""
    assert state.weather_date == ""


def test_default_active_task_empty():
    state = EvaState()
    assert state.active_task == ""
    assert state.active_task_end == ""
    assert state.active_task_rewards == {}


def test_default_player_inventory_empty():
    state = EvaState()
    assert state.player_inventory == []


def test_default_player_collectables_empty():
    state = EvaState()
    assert state.player_collectables == []


def test_default_care_streak_zero():
    state = EvaState()
    assert state.care_streak == 0
    assert state.last_streak_date == ""


def test_default_gifts_given_names_empty():
    state = EvaState()
    assert state.gifts_given_names == []


def test_inventory_not_shared_between_instances():
    a = EvaState()
    b = EvaState()
    a.player_inventory.append("Perfume")
    assert b.player_inventory == []
