from __future__ import annotations

import random
from datetime import datetime

from eva import EvaState

WEATHER_TYPES = ["sunny", "rainy", "cloudy", "stormy", "snowy"]

WEATHER_LABELS = {
    "sunny":  "☀ Soleado",
    "rainy":  "🌧 Lluvioso",
    "cloudy": "☁ Nublado",
    "stormy": "⛈ Tormentoso",
    "snowy":  "🌨 Nevado",
}


def get_or_refresh_weather(state: EvaState, now: datetime) -> str:
    """Return today's weather. Re-rolls and updates state if the date has changed."""
    today = now.date().isoformat()
    if state.weather_date != today:
        state.weather = random.choice(WEATHER_TYPES)
        state.weather_date = today
    return state.weather


def get_weather_label(weather: str) -> str:
    """Return the display label (emoji + name) for a weather type."""
    return WEATHER_LABELS.get(weather, weather)
