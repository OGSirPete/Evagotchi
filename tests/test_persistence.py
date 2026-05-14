import json
import pytest
from datetime import datetime
from pathlib import Path

from eva import EvaState, LifeStage
from persistence import save, load, is_save_present


@pytest.fixture
def tmp_save(tmp_path):
    return tmp_path / "save.json"


def test_save_creates_file(tmp_save):
    save(EvaState(), tmp_save)
    assert tmp_save.exists()


def test_load_restores_stats(tmp_save):
    state = EvaState(hunger=42.5, happiness=77.0, energy=60.0, health=88.0)
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.hunger == pytest.approx(42.5)
    assert loaded.happiness == pytest.approx(77.0)
    assert loaded.energy == pytest.approx(60.0)
    assert loaded.health == pytest.approx(88.0)


def test_load_restores_life_stage(tmp_save):
    state = EvaState(life_stage=LifeStage.TEEN)
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.life_stage == LifeStage.TEEN


def test_load_restores_lockout_state(tmp_save):
    state = EvaState(is_locked_out=True)
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.is_locked_out is True


def test_load_restores_first_boot_date(tmp_save):
    state = EvaState(first_boot_date="2024-01-15")
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.first_boot_date == "2024-01-15"


def test_load_restores_last_apology_at(tmp_save):
    state = EvaState(last_apology_at="2024-01-15T12:00:00")
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.last_apology_at == "2024-01-15T12:00:00"


def test_load_returns_timestamp(tmp_save):
    before = datetime.now().replace(microsecond=0)
    save(EvaState(), tmp_save)
    _, last_saved = load(tmp_save)
    after = datetime.now()
    assert before <= last_saved <= after


def test_is_save_present_false_when_missing(tmp_path):
    assert is_save_present(tmp_path / "missing.json") is False


def test_is_save_present_true_after_save(tmp_save):
    save(EvaState(), tmp_save)
    assert is_save_present(tmp_save) is True


def test_load_missing_file_raises_save_file_error(tmp_path):
    from persistence import SaveFileError
    with pytest.raises(SaveFileError):
        load(tmp_path / "nonexistent.json")


def test_load_corrupt_json_raises_save_file_error(tmp_save):
    from persistence import SaveFileError
    tmp_save.write_text("not json {{{", encoding="utf-8")
    with pytest.raises(SaveFileError):
        load(tmp_save)


def test_load_missing_key_raises_save_file_error(tmp_save):
    from persistence import SaveFileError
    tmp_save.write_text('{"hunger": 50}', encoding="utf-8")
    with pytest.raises(SaveFileError):
        load(tmp_save)


def test_load_unknown_life_stage_raises_save_file_error(tmp_save):
    from persistence import SaveFileError
    import json as _json
    data = {"hunger": 50.0, "happiness": 50.0, "energy": 50.0, "health": 50.0,
            "life_stage": "dragon", "is_locked_out": False,
            "first_boot_date": "", "last_saved_at": "2024-01-01T12:00:00",
            "last_apology_at": ""}
    tmp_save.write_text(_json.dumps(data), encoding="utf-8")
    with pytest.raises(SaveFileError):
        load(tmp_save)


def test_round_trip_last_saved_at_is_populated(tmp_save):
    state = EvaState()
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.last_saved_at != ""


def test_save_and_load_hygiene(tmp_save):
    state = EvaState(hygiene=75.0)
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.hygiene == pytest.approx(75.0)


def test_save_and_load_weather(tmp_save):
    state = EvaState(weather="sunny", weather_date="2026-05-14")
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.weather == "sunny"
    assert loaded.weather_date == "2026-05-14"


def test_save_and_load_active_task(tmp_save):
    state = EvaState(active_task="Sport", active_task_end="2026-05-14T18:00:00",
                     active_task_rewards={"health": 15, "hygiene": -10})
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.active_task == "Sport"
    assert loaded.active_task_end == "2026-05-14T18:00:00"
    assert loaded.active_task_rewards == {"health": 15, "hygiene": -10}


def test_save_and_load_player_inventory(tmp_save):
    state = EvaState(player_inventory=["Perfume", "Bebida energética"])
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.player_inventory == ["Perfume", "Bebida energética"]


def test_save_and_load_player_collectables(tmp_save):
    state = EvaState(player_collectables=["💌 Handwritten Note"])
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.player_collectables == ["💌 Handwritten Note"]


def test_save_and_load_care_streak(tmp_save):
    state = EvaState(care_streak=5, last_streak_date="2026-05-14")
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.care_streak == 5
    assert loaded.last_streak_date == "2026-05-14"


def test_save_and_load_gifts_given_names(tmp_save):
    state = EvaState(gifts_given_names=["Flores", "Perfume"])
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.gifts_given_names == ["Flores", "Perfume"]


def test_old_save_loads_with_defaults(tmp_save):
    old_data = {
        "hunger": 80.0, "happiness": 80.0, "energy": 80.0, "health": 80.0,
        "life_stage": "baby", "is_locked_out": False,
        "first_boot_date": "2026-01-01",
        "last_saved_at": "2026-01-01T12:00:00",
        "last_apology_at": "",
    }
    tmp_save.write_text(json.dumps(old_data), encoding="utf-8")
    loaded, _ = load(tmp_save)
    assert loaded.hygiene == pytest.approx(100.0)
    assert loaded.player_inventory == []
    assert loaded.player_collectables == []
    assert loaded.care_streak == 0
    assert loaded.active_task == ""
    assert loaded.gifts_given_names == []
    assert loaded.weather == ""
    assert loaded.weather_date == ""
    assert loaded.active_task_end == ""
    assert loaded.active_task_rewards == {}
    assert loaded.last_streak_date == ""
