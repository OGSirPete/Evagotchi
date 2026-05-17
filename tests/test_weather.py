import pytest
from datetime import datetime
from eva import EvaState
from weather import get_or_refresh_weather, get_weather_label, WEATHER_TYPES


def test_returns_valid_weather_type():
    state = EvaState()
    result = get_or_refresh_weather(state, datetime(2026, 5, 14, 12, 0))
    assert result in WEATHER_TYPES


def test_sets_weather_date():
    state = EvaState()
    get_or_refresh_weather(state, datetime(2026, 5, 14, 12, 0))
    assert state.weather_date == "2026-05-14"


def test_does_not_reroll_same_day():
    state = EvaState(weather="sunny", weather_date="2026-05-14")
    result = get_or_refresh_weather(state, datetime(2026, 5, 14, 15, 0))
    assert result == "sunny"
    assert state.weather == "sunny"


def test_rerolls_on_new_day():
    # Run 100 times resetting the date to yesterday each time.
    # At least one result must differ from "sunny" (probability of all 100 rolls being "sunny" = (1/5)^100 ≈ 0).
    state = EvaState(weather="sunny")
    now = datetime(2026, 5, 14, 8, 0)
    results = set()
    for _ in range(100):
        state.weather_date = "2026-05-13"
        get_or_refresh_weather(state, now)
        results.add(state.weather)
    assert len(results) > 1
    assert all(w in WEATHER_TYPES for w in results)



def test_weather_label_contains_text():
    assert "Soleado" in get_weather_label("sunny")
    assert "Lluvioso" in get_weather_label("rainy")
    assert "Nublado" in get_weather_label("cloudy")
    assert "Tormentoso" in get_weather_label("stormy")
    assert "Nevado" in get_weather_label("snowy")


def test_weather_label_unknown_returns_input():
    assert get_weather_label("hail") == "hail"
