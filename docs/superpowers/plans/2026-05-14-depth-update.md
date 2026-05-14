# Evagotchi Depth Update Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add hygiene stat, real-time clock, daily weather system, timed activities, functional consumable gifts, and an Eva-to-player collectable gifting system.

**Architecture:** Flat `EvaState` extension with new focused modules (`weather.py`, `activities.py`, `collectables.py`). All new state fields default-safe for backwards-compatible save file migration. UI changes are purely additive to `display.py` and `input_handler.py`.

**Tech Stack:** Python 3, pygame, pytest, JSON data files.

**Baseline:** 3 pre-existing test failures in `tests/test_actions.py` due to hardcoded English strings in a Spanish-localised game. These are fixed in Task 6.

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `eva.py` | Modify | Add 10 new state fields (hygiene, weather, tasks, inventory, collectables, streak) |
| `persistence.py` | Modify | Serialize/deserialize new fields; defaults for old saves |
| `events.py` | Modify | Add hygiene decay; low-hygiene happiness multiplier |
| `weather.py` | Create | Daily weather roll + label lookup |
| `data/activities.json` | Create | Activity definitions (name, duration, rewards, weather flag) |
| `activities.py` | Create | Start/check/cancel activity; reward application |
| `actions.py` | Modify | `give_gift` rework; `get_available_actions` adds activities/cancel |
| `data/gifts.json` | Modify | Add 5 functional consumable gifts + Vitamins passive boost |
| `collectables.py` | Create | Inventory auto-use; care streak; milestone checks |
| `data/strings.json` | Modify | New UI/action/response/weather localisation keys |
| `display.py` | Modify | Top bar (clock+weather); 5th stat bar; activity busy screen; gallery |
| `input_handler.py` | Modify | Third icon support (gallery); left/right wrap at 3 |
| `main.py` | Modify | Wire all new systems into game loop |
| `tests/test_eva.py` | Modify | Tests for new EvaState fields |
| `tests/test_persistence.py` | Modify | Round-trip tests for new fields; old-save migration |
| `tests/test_events.py` | Modify | Hygiene decay and low-hygiene effect tests |
| `tests/test_weather.py` | Create | Weather roll and label tests |
| `tests/test_activities.py` | Create | Activity start/check/cancel/reward tests |
| `tests/test_actions.py` | Modify | Fix 3 pre-existing failures; add gift/action tests |
| `tests/test_collectables.py` | Create | Inventory, streak, milestone, badge tests |

---

## Task 1: EvaState — new fields

**Files:**
- Modify: `eva.py`
- Modify: `tests/test_eva.py`

- [ ] **Step 1.1: Write failing tests**

Add to `tests/test_eva.py`:

```python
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
```

- [ ] **Step 1.2: Run to confirm failures**

```
pytest tests/test_eva.py -q --tb=short
```
Expected: 8 failures ("has no attribute 'hygiene'", etc.)

- [ ] **Step 1.3: Implement — replace `eva.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class LifeStage(Enum):
    BABY = "baby"
    TEEN = "teen"
    ADULT = "adult"


@dataclass
class EvaState:
    hunger: float = 100.0
    happiness: float = 100.0
    energy: float = 100.0
    health: float = 100.0
    hygiene: float = 100.0
    life_stage: LifeStage = LifeStage.BABY
    is_locked_out: bool = False
    first_boot_date: str = ""
    last_saved_at: str = ""
    last_apology_at: str = ""
    weather: str = ""
    weather_date: str = ""
    active_task: str = ""
    active_task_end: str = ""
    active_task_rewards: dict = field(default_factory=dict)
    player_inventory: list = field(default_factory=list)
    player_collectables: list = field(default_factory=list)
    care_streak: int = 0
    last_streak_date: str = ""
    gifts_given_names: list = field(default_factory=list)
```

- [ ] **Step 1.4: Run tests to confirm pass**

```
pytest tests/test_eva.py -q --tb=short
```
Expected: all pass.

- [ ] **Step 1.5: Commit**

```
git add eva.py tests/test_eva.py
git commit -m "feat: extend EvaState with hygiene, weather, activities, inventory, collectables fields"
```

---

## Task 2: Persistence — new fields + migration

**Files:**
- Modify: `persistence.py`
- Modify: `tests/test_persistence.py`

- [ ] **Step 2.1: Write failing tests**

Add to `tests/test_persistence.py`:

```python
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
    state = EvaState(active_task="Sport", active_task_end="2026-05-14T18:00:00")
    state.active_task_rewards = {"health": 15, "hygiene": -10}
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.active_task == "Sport"
    assert loaded.active_task_end == "2026-05-14T18:00:00"
    assert loaded.active_task_rewards == {"health": 15, "hygiene": -10}


def test_save_and_load_player_inventory(tmp_save):
    state = EvaState()
    state.player_inventory = ["Perfume", "Bebida energética"]
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.player_inventory == ["Perfume", "Bebida energética"]


def test_save_and_load_player_collectables(tmp_save):
    state = EvaState()
    state.player_collectables = ["💌 Handwritten Note"]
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
    state = EvaState()
    state.gifts_given_names = ["Flores", "Perfume"]
    save(state, tmp_save)
    loaded, _ = load(tmp_save)
    assert loaded.gifts_given_names == ["Flores", "Perfume"]


def test_old_save_loads_with_defaults(tmp_save):
    import json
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
```

- [ ] **Step 2.2: Run to confirm failures**

```
pytest tests/test_persistence.py -q --tb=short
```
Expected: ~8 failures.

- [ ] **Step 2.3: Implement — replace `persistence.py`**

```python
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from eva import EvaState, LifeStage

DEFAULT_SAVE_PATH = Path.home() / ".evagotchi" / "save.json"


class SaveFileError(Exception):
    """Raised when a save file cannot be loaded; wraps the underlying cause."""


def save(state: EvaState, path: Path = DEFAULT_SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "hunger": state.hunger,
        "happiness": state.happiness,
        "energy": state.energy,
        "health": state.health,
        "hygiene": state.hygiene,
        "life_stage": state.life_stage.value,
        "is_locked_out": state.is_locked_out,
        "first_boot_date": state.first_boot_date,
        "last_saved_at": datetime.now().isoformat(timespec="seconds"),
        "last_apology_at": state.last_apology_at,
        "weather": state.weather,
        "weather_date": state.weather_date,
        "active_task": state.active_task,
        "active_task_end": state.active_task_end,
        "active_task_rewards": state.active_task_rewards,
        "player_inventory": state.player_inventory,
        "player_collectables": state.player_collectables,
        "care_streak": state.care_streak,
        "last_streak_date": state.last_streak_date,
        "gifts_given_names": state.gifts_given_names,
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load(path: Path = DEFAULT_SAVE_PATH) -> tuple[EvaState, datetime]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise SaveFileError(f"No save file at {path}") from e
    except json.JSONDecodeError as e:
        raise SaveFileError(f"Save file is corrupt: {path}") from e
    try:
        last_saved_raw = data["last_saved_at"]
        state = EvaState(
            hunger=data["hunger"],
            happiness=data["happiness"],
            energy=data["energy"],
            health=data["health"],
            hygiene=data.get("hygiene", 100.0),
            life_stage=LifeStage(data["life_stage"]),
            is_locked_out=data["is_locked_out"],
            first_boot_date=data["first_boot_date"],
            last_saved_at=last_saved_raw,
            last_apology_at=data.get("last_apology_at", ""),
            weather=data.get("weather", ""),
            weather_date=data.get("weather_date", ""),
            active_task=data.get("active_task", ""),
            active_task_end=data.get("active_task_end", ""),
            active_task_rewards=data.get("active_task_rewards", {}),
            player_inventory=data.get("player_inventory", []),
            player_collectables=data.get("player_collectables", []),
            care_streak=data.get("care_streak", 0),
            last_streak_date=data.get("last_streak_date", ""),
            gifts_given_names=data.get("gifts_given_names", []),
        )
        last_saved = datetime.fromisoformat(last_saved_raw)
    except (KeyError, ValueError) as e:
        raise SaveFileError(f"Save file has unexpected schema: {e}") from e
    return state, last_saved


def is_save_present(path: Path = DEFAULT_SAVE_PATH) -> bool:
    return path.exists()
```

- [ ] **Step 2.4: Run tests**

```
pytest tests/test_persistence.py -q --tb=short
```
Expected: all pass.

- [ ] **Step 2.5: Commit**

```
git add persistence.py tests/test_persistence.py
git commit -m "feat: persist all new EvaState fields; old saves migrate with defaults"
```

---

## Task 3: Hygiene decay + low-hygiene effect

**Files:**
- Modify: `events.py`
- Modify: `tests/test_events.py`

- [ ] **Step 3.1: Write failing tests**

Add to `tests/test_events.py`:

```python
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
```

- [ ] **Step 3.2: Run to confirm failures**

```
pytest tests/test_events.py -q --tb=short
```
Expected: 6 failures.

- [ ] **Step 3.3: Implement — replace `events.py`**

```python
from __future__ import annotations

from datetime import datetime, date

from eva import EvaState, LifeStage

# Decay rates (units per second)
_HUNGER_DECAY_PS   = 100.0 / (4 * 3600)      # zero in 4 h
_HAPPINESS_DECAY_PS = 100.0 / (6 * 3600)     # zero in 6 h
_ENERGY_DECAY_PS   = 100.0 / (10 * 3600)     # zero in 10 waking h
_ENERGY_RECHARGE_PS = 100.0 / (10 * 3600)    # full in 10 h sleep
_HYGIENE_DECAY_PS  = 100.0 / (8 * 3600)      # zero in 8 waking h
_HEALTH_DECAY_PS   = 1.0 / 60                # -1 per minute per zero stat

SLEEP_START = 22   # 10 PM
SLEEP_END = 8      # 8 AM


def is_sleeping(now: datetime) -> bool:
    return now.hour >= SLEEP_START or now.hour < SLEEP_END


def get_life_stage(first_boot_date: str, now: datetime) -> LifeStage:
    first = date.fromisoformat(first_boot_date)
    days = (now.date() - first).days
    if days <= 2:
        return LifeStage.BABY
    if days <= 9:
        return LifeStage.TEEN
    return LifeStage.ADULT


def apply_decay(state: EvaState, elapsed_seconds: float, sleeping: bool) -> None:
    """Mutates state in-place based on elapsed real seconds."""
    elapsed_seconds = max(0.0, elapsed_seconds)
    if sleeping:
        state.energy = min(100.0, state.energy + _ENERGY_RECHARGE_PS * elapsed_seconds)
        return

    mult = 0.5 if state.life_stage == LifeStage.BABY else 1.0

    # hygiene < 20 accelerates happiness decay by 1.5x
    hygiene_mult = 1.5 if state.hygiene < 20.0 else 1.0

    state.hunger    = max(0.0, state.hunger    - _HUNGER_DECAY_PS   * mult * elapsed_seconds)
    state.happiness = max(0.0, state.happiness - _HAPPINESS_DECAY_PS * mult * hygiene_mult * elapsed_seconds)
    state.energy    = max(0.0, state.energy    - _ENERGY_DECAY_PS   * mult * elapsed_seconds)
    state.hygiene   = max(0.0, state.hygiene   - _HYGIENE_DECAY_PS  * mult * elapsed_seconds)

    zero_count = (
        (1 if state.hunger    == 0.0 else 0)
        + (1 if state.happiness == 0.0 else 0)
        + (1 if state.energy    == 0.0 else 0)
    )
    if zero_count > 0:
        state.health = max(0.0, state.health - _HEALTH_DECAY_PS * mult * zero_count * elapsed_seconds)

    if state.health <= 0.0 and not state.is_locked_out:
        state.is_locked_out = True
```

- [ ] **Step 3.4: Run all tests**

```
pytest tests/test_events.py tests/test_eva.py tests/test_persistence.py -q --tb=short
```
Expected: all pass.

- [ ] **Step 3.5: Commit**

```
git add events.py tests/test_events.py
git commit -m "feat: add hygiene decay; low hygiene accelerates happiness loss"
```

---

## Task 4: Weather module

**Files:**
- Create: `weather.py`
- Create: `tests/test_weather.py`

- [ ] **Step 4.1: Write failing tests — create `tests/test_weather.py`**

```python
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
    # At least one result must differ from "sunny" (probability ~(4/5)^100 ≈ 0 of all being sunny).
    state = EvaState(weather="sunny")
    now = datetime(2026, 5, 14, 8, 0)
    results = set()
    for _ in range(100):
        state.weather_date = "2026-05-13"
        get_or_refresh_weather(state, now)
        results.add(state.weather)
    assert len(results) > 1


def test_weather_label_contains_emoji():
    assert "☀" in get_weather_label("sunny")
    assert "🌧" in get_weather_label("rainy")
    assert "☁" in get_weather_label("cloudy")
    assert "⛈" in get_weather_label("stormy")
    assert "🌨" in get_weather_label("snowy")


def test_weather_label_unknown_returns_input():
    assert get_weather_label("hail") == "hail"
```

- [ ] **Step 4.2: Run to confirm failures**

```
pytest tests/test_weather.py -q --tb=short
```
Expected: ModuleNotFoundError for `weather`.

- [ ] **Step 4.3: Create `weather.py`**

```python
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
```

- [ ] **Step 4.4: Run tests**

```
pytest tests/test_weather.py -q --tb=short
```
Expected: all pass.

- [ ] **Step 4.5: Commit**

```
git add weather.py tests/test_weather.py
git commit -m "feat: add weather module with daily roll and label lookup"
```

---

## Task 5: Activities data file + module

**Files:**
- Create: `data/activities.json`
- Create: `activities.py`
- Create: `tests/test_activities.py`

- [ ] **Step 5.1: Create `data/activities.json`**

```json
[
  {"name": "Sport",            "key": "sport",   "duration_minutes": 60, "always": true,  "rewards": {"health": 15, "hygiene": -10}},
  {"name": "Skincare",         "key": "skincare","duration_minutes": 30, "always": true,  "rewards": {"hygiene": 25, "happiness": 5}},
  {"name": "Studying",         "key": "studying","duration_minutes": 60, "always": true,  "rewards": {"happiness": 15}},
  {"name": "Nap",              "key": "nap",     "duration_minutes": 45, "always": true,  "rewards": {"energy": 20}},
  {"name": "Go to the park",   "key": "park",    "duration_minutes": 45, "always": false, "weather": "sunny",  "rewards": {"happiness": 20, "health": 10}},
  {"name": "Watch a movie",    "key": "movie",   "duration_minutes": 90, "always": false, "weather": "rainy",  "rewards": {"happiness": 20, "energy": 15}},
  {"name": "Take a walk",      "key": "walk",    "duration_minutes": 30, "always": false, "weather": "cloudy", "rewards": {"health": 10, "hygiene": 10}},
  {"name": "Stay in & read",   "key": "read",    "duration_minutes": 60, "always": false, "weather": "stormy", "rewards": {"happiness": 20}},
  {"name": "Build a snowman",  "key": "snowman", "duration_minutes": 45, "always": false, "weather": "snowy",  "rewards": {"happiness": 20, "energy": 10}}
]
```

- [ ] **Step 5.2: Write failing tests — create `tests/test_activities.py`**

```python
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
```

- [ ] **Step 5.3: Run to confirm failures**

```
pytest tests/test_activities.py -q --tb=short
```
Expected: ModuleNotFoundError for `activities`.

- [ ] **Step 5.4: Create `activities.py`**

```python
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from eva import EvaState

DATA_DIR = Path(__file__).parent / "data"


def load_activities() -> list[dict]:
    return json.loads((DATA_DIR / "activities.json").read_text(encoding="utf-8"))


def get_available_activities(state: EvaState, now: datetime) -> list[dict]:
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


def start_activity(state: EvaState, activity: dict, now: datetime) -> None:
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


def _apply_rewards(state: EvaState, rewards: dict) -> None:
    for stat, amount in rewards.items():
        current = getattr(state, stat, None)
        if current is not None:
            setattr(state, stat, max(0.0, min(100.0, current + amount)))
```

- [ ] **Step 5.5: Run tests**

```
pytest tests/test_activities.py -q --tb=short
```
Expected: all pass.

- [ ] **Step 5.6: Commit**

```
git add data/activities.json activities.py tests/test_activities.py
git commit -m "feat: add activities system with start/check/cancel and offline completion"
```

---

## Task 6: Gift system rework + fix pre-existing test failures

**Files:**
- Modify: `actions.py`
- Modify: `data/gifts.json`
- Modify: `tests/test_actions.py`

- [ ] **Step 6.1: Add new tests and fix broken tests in `tests/test_actions.py`**

Replace the three broken tests and add new ones. Find these three tests and replace them:

Replace `test_apologize_not_available_when_not_locked`:
```python
def test_apologize_not_available_when_not_locked():
    state = EvaState(is_locked_out=False)
    _, msg = apologize(state, datetime(2024, 1, 1, 12, 0))
    assert state.is_locked_out is False
    assert isinstance(msg, str) and len(msg) > 0
```

Replace `test_only_apologize_when_locked_out`:
```python
def test_only_apologize_when_locked_out():
    from strings import get_strings
    state = EvaState(is_locked_out=True)
    waking_time = datetime(2024, 1, 1, 12, 0)
    actions = get_available_actions(state, waking_time)
    assert actions == [get_strings()["actions"]["apologize"]]
```

Replace `test_full_action_list_when_normal`:
```python
def test_full_action_list_when_normal():
    from strings import get_strings
    S = get_strings()
    state = EvaState()
    waking_time = datetime(2024, 1, 1, 12, 0)
    actions = get_available_actions(state, waking_time)
    assert S["actions"]["feed"] in actions
    assert S["actions"]["play"] in actions
    assert S["actions"]["sleep"] in actions
    assert S["actions"]["gift"] in actions
    assert S["actions"]["activities"] in actions
```

Then add these new tests at the bottom of the file:
```python
def test_active_task_returns_only_cancel():
    from strings import get_strings
    state = EvaState(active_task="Sport")
    waking_time = datetime(2024, 1, 1, 12, 0)
    actions = get_available_actions(state, waking_time)
    assert actions == [get_strings()["actions"]["cancel_activity"]]


def test_give_functional_gift_adds_to_inventory():
    state = EvaState(happiness=50.0)
    gift = {
        "name": "Perfume", "happiness_boost": 5, "description": "...",
        "effect": {"stat": "hygiene", "amount": 25, "trigger_below": 30},
    }
    give_gift(state, gift, {})
    assert "Perfume" in state.player_inventory
    assert state.happiness == pytest.approx(55.0)


def test_give_functional_gift_does_not_apply_effect_immediately():
    state = EvaState(hygiene=50.0)
    gift = {
        "name": "Perfume", "happiness_boost": 0, "description": "...",
        "effect": {"stat": "hygiene", "amount": 25, "trigger_below": 30},
    }
    give_gift(state, gift, {})
    assert state.hygiene == pytest.approx(50.0)


def test_give_passive_gift_with_health_boost():
    state = EvaState(health=70.0)
    gift = {"name": "Vitaminas", "happiness_boost": 0, "health_boost": 15, "description": "..."}
    give_gift(state, gift, {})
    assert state.health == pytest.approx(85.0)


def test_give_gift_tracks_name_in_gifts_given():
    state = EvaState()
    gift = {"name": "Flores", "happiness_boost": 20, "description": "..."}
    give_gift(state, gift, {})
    assert "Flores" in state.gifts_given_names


def test_give_gift_deduplicates_gift_names():
    state = EvaState()
    gift = {"name": "Flores", "happiness_boost": 20, "description": "..."}
    give_gift(state, gift, {})
    give_gift(state, gift, {})
    assert state.gifts_given_names.count("Flores") == 1
```

- [ ] **Step 6.2: Run to confirm failures**

```
pytest tests/test_actions.py -q --tb=short
```
Expected: failures on the 6 new tests + the 3 broken tests still failing.

- [ ] **Step 6.3: Update `data/gifts.json`**

Replace the entire file:
```json
[
  {
    "name": "Peluche de Hello Kitty",
    "happiness_boost": 25,
    "description": "Un peluche de Hello Kitty. A Eva le encanta."
  },
  {
    "name": "Flores",
    "happiness_boost": 20,
    "description": "Un ramo de flores, sus favoritas."
  },
  {
    "name": "Vitaminas",
    "happiness_boost": 0,
    "health_boost": 15,
    "description": "Un multivitamínico. Le hará bien."
  },
  {
    "name": "Perfume",
    "happiness_boost": 5,
    "description": "Un perfume delicado. Eva lo usará cuando lo necesite.",
    "effect": {"stat": "hygiene", "amount": 25, "trigger_below": 30}
  },
  {
    "name": "Baño de burbujas",
    "happiness_boost": 5,
    "description": "Sales de baño relajantes. Perfectas para cuando esté sucia.",
    "effect": {"stat": "hygiene", "amount": 40, "trigger_below": 20}
  },
  {
    "name": "Bebida energética",
    "happiness_boost": 0,
    "description": "Una bebida energética. Eva la guardará para cuando la necesite.",
    "effect": {"stat": "energy", "amount": 30, "trigger_below": 25}
  },
  {
    "name": "Chocolatinas",
    "happiness_boost": 5,
    "description": "Chocolate con leche. Eva las guardará para animarse.",
    "effect": {"stat": "happiness", "amount": 20, "trigger_below": 30}
  },
  {
    "name": "Barrita proteica",
    "happiness_boost": 0,
    "description": "Una barrita de proteínas. Eva la usará cuando tenga hambre.",
    "effect": {"stat": "hunger", "amount": 20, "trigger_below": 30}
  }
]
```

- [ ] **Step 6.4: Update `actions.py` — replace `give_gift` and `get_available_actions`**

Replace `give_gift`:
```python
def give_gift(state: EvaState, gift: dict, traits: dict) -> None:
    bonus = traits.get("gift_preferences", {}).get(gift["name"], 0)
    happiness_boost = gift.get("happiness_boost", 0) + bonus
    if happiness_boost:
        state.happiness = max(0.0, min(100.0, state.happiness + happiness_boost))
    health_boost = gift.get("health_boost", 0)
    if health_boost:
        state.health = max(0.0, min(100.0, state.health + health_boost))
    if "effect" in gift:
        state.player_inventory.append(gift["name"])
    if gift["name"] not in state.gifts_given_names:
        state.gifts_given_names.append(gift["name"])
```

Replace `get_available_actions`:
```python
def get_available_actions(state: EvaState, now: datetime) -> list[str]:
    S = get_strings()
    if is_sleeping(now):
        return []
    if state.is_locked_out:
        return [S["actions"]["apologize"]]
    if state.active_task:
        return [S["actions"]["cancel_activity"]]
    return [
        S["actions"]["feed"],
        S["actions"]["play"],
        S["actions"]["sleep"],
        S["actions"]["gift"],
        S["actions"]["activities"],
    ]
```

- [ ] **Step 6.5: Run tests**

```
pytest tests/test_actions.py -q --tb=short
```
Expected: all pass (including the 3 previously broken tests).

- [ ] **Step 6.6: Run full suite**

```
pytest tests/ -q --tb=short
```
Expected: all pass.

- [ ] **Step 6.7: Commit**

```
git add actions.py data/gifts.json tests/test_actions.py
git commit -m "feat: rework gift system with functional consumables and health_boost; fix broken string tests"
```

---

## Task 7: Collectables module

**Files:**
- Create: `collectables.py`
- Create: `tests/test_collectables.py`

- [ ] **Step 7.1: Write failing tests — create `tests/test_collectables.py`**

```python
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
```

- [ ] **Step 7.2: Run to confirm failures**

```
pytest tests/test_collectables.py -q --tb=short
```
Expected: ModuleNotFoundError for `collectables`.

- [ ] **Step 7.3: Create `collectables.py`**

```python
from __future__ import annotations

from datetime import datetime

from eva import EvaState, LifeStage

ALL_COLLECTABLES = [
    "💌 Handwritten Note",
    "🎀 Ribbon",
    "🌟 Gold Star",
    "🏅 Activity Badge",
    "🪞 Little Mirror",
    "🎂 Birthday Cake Drawing",
    "💎 Crystal",
]

_CARE_STATS = ("hunger", "happiness", "energy", "health", "hygiene")


def apply_inventory(state: EvaState) -> list[str]:
    """Auto-use inventory items whose trigger stat is below threshold.

    Returns list of item names that were consumed.
    """
    from actions import load_gifts
    gifts_by_name = {g["name"]: g for g in load_gifts() if "effect" in g}
    used: list[str] = []
    remaining: list[str] = []
    for item_name in state.player_inventory:
        gift = gifts_by_name.get(item_name)
        if gift:
            effect = gift["effect"]
            stat_val = getattr(state, effect["stat"], 100.0)
            if stat_val < effect["trigger_below"]:
                setattr(
                    state,
                    effect["stat"],
                    max(0.0, min(100.0, stat_val + effect["amount"])),
                )
                used.append(item_name)
            else:
                remaining.append(item_name)
        else:
            remaining.append(item_name)
    state.player_inventory = remaining
    return used


def update_care_streak(state: EvaState, now: datetime) -> None:
    """Increment or reset care_streak when the calendar date changes.

    Only acts once per real day. Call on every game tick.
    """
    today = now.date().isoformat()
    if state.last_streak_date == today:
        return
    prev_date = state.last_streak_date
    state.last_streak_date = today
    if not prev_date:
        return  # First run — just record the date
    if state.is_locked_out:
        state.care_streak = 0
    elif all(getattr(state, s) >= 50.0 for s in _CARE_STATS):
        state.care_streak += 1
    else:
        state.care_streak = 0


def award_activity_badge(state: EvaState) -> str | None:
    """Award 🏅 Activity Badge the first time an activity completes.

    Returns the name if awarded, else None.
    """
    name = "🏅 Activity Badge"
    if name not in state.player_collectables:
        state.player_collectables.append(name)
        return name
    return None


def check_milestones(state: EvaState, now: datetime) -> list[str]:
    """Check all milestone conditions. Award and return any newly earned collectables."""
    earned: list[str] = []

    def award(name: str) -> None:
        if name not in state.player_collectables:
            state.player_collectables.append(name)
            earned.append(name)

    if state.care_streak >= 3:
        award("💌 Handwritten Note")
    if state.care_streak >= 7:
        award("🎀 Ribbon")
    if all(getattr(state, s) >= 80.0 for s in _CARE_STATS):
        award("🌟 Gold Star")
    if len(state.gifts_given_names) >= 5:
        award("🪞 Little Mirror")
    if state.life_stage == LifeStage.ADULT:
        award("🎂 Birthday Cake Drawing")
    if all(getattr(state, s) == 100.0 for s in _CARE_STATS):
        award("💎 Crystal")

    return earned
```

- [ ] **Step 7.4: Run tests**

```
pytest tests/test_collectables.py -q --tb=short
```
Expected: all pass.

- [ ] **Step 7.5: Run full suite**

```
pytest tests/ -q --tb=short
```
Expected: all pass.

- [ ] **Step 7.6: Commit**

```
git add collectables.py tests/test_collectables.py
git commit -m "feat: add collectables module — inventory auto-use, care streak, milestones"
```

---

## Task 8: Strings localisation update

**Files:**
- Modify: `data/strings.json`

No unit tests needed (strings are static data; callers validate key presence implicitly at runtime).

- [ ] **Step 8.1: Replace `data/strings.json`**

```json
{
  "ui": {
    "window_title": "Evagotchi",
    "stats_header": "── Stats ──",
    "stat_hunger": "Hambre",
    "stat_happiness": "Felicidad",
    "stat_energy": "Energía",
    "stat_health": "Salud",
    "stat_hygiene": "Higiene",
    "stats_close_hint": "[Select] para cerrar",
    "menu_header": "── Menu ──",
    "menu_confirm_hint": "[Select] para confirmar",
    "message_continue_hint": "[Select] para continuar",
    "icon_stats": "Stats",
    "icon_menu": "Menu",
    "icon_collection": "Colección",
    "sleeping_message": "Eva esta durmiendo…",
    "sleeping_hint": "Vuelve a las 8 AM.",
    "gallery_header": "── Colección ──",
    "gallery_empty": "Aún sin coleccionables.",
    "activity_busy_title": "Eva está ocupada…",
    "activity_cancel_hint": "[Menu] para cancelar"
  },
  "actions": {
    "feed": "Dar de comer",
    "play": "Jugar mini-juego",
    "sleep": "Poner a dormir",
    "gift": "Dar regalo",
    "apologize": "Pedir perdón",
    "activities": "Actividades",
    "cancel_activity": "Cancelar tarea",
    "back": "Volver"
  },
  "responses": {
    "feed": "Mmmm, {name}!",
    "gift": "Oh, {name}! Gracias! 🎁",
    "gift_consumable": "{name} guardado! Eva lo usará cuando lo necesite. 💝",
    "inventory_used": "Eva usó su {name}! ✨",
    "sleep": "Buenas noches... 💤",
    "apology_not_upset": "Eva no está enfadada ahora.",
    "apology_cooldown": "Eva necesita {remaining}s antes de estar lista para escuchar tus disculpas.",
    "activity_start": "{name} empezado! Vuelve en {minutes} min.",
    "activity_complete": "{name} completado! 🎉",
    "activity_cancel": "Actividad cancelada.",
    "collectable_earned": "Eva te regaló: {name}! 🎁"
  },
  "minigames": {
    "menu_reaction": "Juego de reflejos",
    "menu_trivia": "Trivia",
    "menu_rps": "Piedra, Papel, Tijeras",
    "reaction_get_ready": "Preparate...",
    "reaction_press_now": ">>> PULSA AHORA! <<<",
    "reaction_result": "Tiempo: {elapsed:.2f}s  ({outcome})",
    "reaction_win_outcome": "GANASTE! 🎉",
    "reaction_lose_outcome": "MUY LENTO 😔",
    "trivia_no_questions": "No hay preguntas de trivia disponibles.",
    "trivia_correct": "Correcto! 🎉",
    "trivia_wrong": "Incorrecto. Era: {correct}",
    "rps_intro": "Piedra, Papel, Tijeras — mejor de 3!",
    "rps_tie": "Eva eligio: {eva_move}\nEmpate!",
    "rps_player_wins_round": "Eva eligio: {eva_move}\nGanaste esta ronda!",
    "rps_eva_wins_round": "Eva eligio: {eva_move}\nEva gana esta ronda!",
    "rps_player_wins": "Ganaste! Eva esta feliz. 🎉",
    "rps_eva_wins": "Eva gana! Y te lo restriega 😏"
  }
}
```

- [ ] **Step 8.2: Run full suite to confirm nothing broke**

```
pytest tests/ -q --tb=short
```
Expected: all pass.

- [ ] **Step 8.3: Commit**

```
git add data/strings.json
git commit -m "feat: add strings for hygiene, weather, activities, collectables, gallery"
```

---

## Task 9: Display updates

**Files:**
- Modify: `display.py`
- Modify: `input_handler.py`

No unit tests (pygame UI). Verify visually by running the game after Task 10.

- [ ] **Step 9.1: Add top-bar constant and update `_draw_eva_sprite` for top-bar offset**

In `display.py`, after the `_STAT_COLORS = {}` line add:
```python
_TOP_BAR_H = 30
```

In `_draw_eva_sprite`, replace:
```python
char_h = _H - 50
```
with:
```python
char_h = _H - 50 - _TOP_BAR_H
```

And replace:
```python
_canvas.blit(scaled, ((_W - sw) // 2, (char_h - sh) // 2))
```
with:
```python
_canvas.blit(scaled, ((_W - sw) // 2, _TOP_BAR_H + (char_h - sh) // 2))
```

- [ ] **Step 9.2: Add `_draw_top_bar` function**

Add after `_draw_background`:
```python
def _draw_top_bar(state: EvaState, now: datetime) -> None:
    from datetime import datetime as _dt
    from weather import get_weather_label
    S = get_strings()
    font = _fonts[18]
    pygame.draw.rect(_canvas, _ICON_ROW_BG, (0, 0, _W, _TOP_BAR_H))
    if state.weather:
        w_surf = font.render(get_weather_label(state.weather), True, _TEXT_COLOR)
        _canvas.blit(w_surf, (8, (_TOP_BAR_H - w_surf.get_height()) // 2))
    time_str = now.strftime("%H:%M")
    t_surf = font.render(time_str, True, _TEXT_COLOR)
    _canvas.blit(t_surf, (_W - t_surf.get_width() - 8, (_TOP_BAR_H - t_surf.get_height()) // 2))
```

- [ ] **Step 9.3: Update `render_state` signature and body**

Change signature from `render_state(state: EvaState)` to `render_state(state: EvaState, now: datetime)` and add the top bar call:

```python
def render_state(state: EvaState, now: datetime) -> None:
    """Draw Eva + top bar + icon row on the main screen."""
    _canvas.fill(_BG_COLOR)
    _draw_background()
    _draw_top_bar(state, now)
    _draw_eva(state)
    _draw_icon_row()
    _present()
```

Add `from datetime import datetime` at the top of `display.py` imports.

- [ ] **Step 9.4: Add hygiene bar to `render_stats_overlay`**

In `render_stats_overlay`, find the `stats` list and add hygiene:
```python
stats = [
    (S["ui"]["stat_hunger"],    state.hunger),
    (S["ui"]["stat_happiness"], state.happiness),
    (S["ui"]["stat_energy"],    state.energy),
    (S["ui"]["stat_health"],    state.health),
    (S["ui"]["stat_hygiene"],   state.hygiene),
]
```

In `init`, add hygiene color to `_STAT_COLORS`:
```python
_STAT_COLORS = {
    S["ui"]["stat_hunger"]:    (255, 165,   0),
    S["ui"]["stat_happiness"]: (255, 220,   0),
    S["ui"]["stat_energy"]:    (100, 200, 255),
    S["ui"]["stat_health"]:    (255,  80,  80),
    S["ui"]["stat_hygiene"]:   (100, 220, 180),
}
```

Reduce `y` spacing to fit 5 bars — change `65 + i * 50` to `55 + i * 42`:
```python
for i, (label, value) in enumerate(stats):
    _draw_stat_row(label, value, 55 + i * 42, _STAT_COLORS[label], font_s)
```

- [ ] **Step 9.5: Update icon row for 3 icons**

Replace `set_selected_icon`:
```python
def set_selected_icon(idx: int) -> None:
    global _selected_icon
    _selected_icon = idx % 3
```

Replace `_draw_icon_row`:
```python
def _draw_icon_row() -> None:
    S = get_strings()
    iy = _H - 50
    pygame.draw.rect(_canvas, _ICON_ROW_BG, (0, iy, _W, 50))
    font = _fonts[18]
    icons = [
        ("icon_stats",   S["ui"]["icon_stats"],      _W // 6),
        ("icon_menu",    S["ui"]["icon_menu"],        _W // 2),
        ("icon_gallery", S["ui"]["icon_collection"], 5 * _W // 6),
    ]
    for i, (tex, label, cx) in enumerate(icons):
        selected = (i == _selected_icon)
        color    = _HIGHLIGHT if selected else (60, 60, 60)
        pygame.draw.rect(_canvas, color, (cx - 18, iy + 4, 36, 30), 2)
        frames = _assets.textures.get(tex)
        if frames and frames[0]:
            icon = pygame.transform.scale(frames[0], (26, 24))
            _canvas.blit(icon, (cx - 13, iy + 7))
        lbl = font.render(label, True, _HIGHLIGHT if selected else _DIM_TEXT)
        _canvas.blit(lbl, (cx - lbl.get_width() // 2, iy + 36))
```

- [ ] **Step 9.6: Add `render_activity_busy` function**

Add after `render_sleeping`:
```python
def render_activity_busy(state: EvaState, now: datetime, remaining_seconds: float) -> None:
    """Show Eva with a countdown overlay while a timed activity is in progress."""
    S = get_strings()
    _canvas.fill(_BG_COLOR)
    _draw_background()
    _draw_top_bar(state, now)
    _draw_eva(state)
    _draw_icon_row()
    _draw_overlay_bg()
    font_t = _fonts[26]
    font_s = _fonts[22]
    font_h = _fonts[18]
    title = font_t.render(S["ui"]["activity_busy_title"], True, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, _TOP_BAR_H + 20))
    task_surf = font_s.render(state.active_task, True, _HIGHLIGHT)
    _canvas.blit(task_surf, (_W // 2 - task_surf.get_width() // 2, _TOP_BAR_H + 55))
    mins = int(remaining_seconds) // 60
    secs = int(remaining_seconds) % 60
    countdown = font_t.render(f"{mins:02d}:{secs:02d}", True, _HIGHLIGHT)
    _canvas.blit(countdown, (_W // 2 - countdown.get_width() // 2, _H // 2 - 20))
    hint = font_h.render(S["ui"]["activity_cancel_hint"], True, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))
    _present()
```

- [ ] **Step 9.7: Add `render_collectables_gallery` function**

Add after `render_activity_busy`:
```python
def render_collectables_gallery(collectables: list[str]) -> None:
    """Show all collectables: earned ones named, unearned ones shown as ???."""
    from collectables import ALL_COLLECTABLES
    S = get_strings()
    _save_snapshot()
    _draw_overlay_bg()
    font_t = _fonts[26]
    font_s = _fonts[18]
    title = font_t.render(S["ui"]["gallery_header"], True, _TEXT_COLOR)
    _canvas.blit(title, (_W // 2 - title.get_width() // 2, 15))
    if not ALL_COLLECTABLES:
        empty = font_s.render(S["ui"]["gallery_empty"], True, _DIM_TEXT)
        _canvas.blit(empty, (_W // 2 - empty.get_width() // 2, _H // 2))
    else:
        items_per_row = 2
        row_h = 36
        start_y = 55
        col_w = _W // items_per_row
        for i, name in enumerate(ALL_COLLECTABLES):
            row = i // items_per_row
            col = i % items_per_row
            x = 8 + col * col_w
            y = start_y + row * row_h
            earned = name in collectables
            color = _TEXT_COLOR if earned else (60, 60, 60)
            display_name = name if earned else "???"
            surf = font_s.render(display_name, True, color)
            _canvas.blit(surf, (x, y))
    hint = font_s.render(S["ui"]["stats_close_hint"], True, _DIM_TEXT)
    _canvas.blit(hint, (_W // 2 - hint.get_width() // 2, _H - 55))
    _present()
```

- [ ] **Step 9.8: Update `input_handler.py` — three-icon navigation**

Replace `get_icon_action`:
```python
def get_icon_action() -> str:
    """Navigate the icon row with Left/Right, confirm with Select.
    Returns 'stats', 'menu', or 'gallery'.
    """
    from display import set_selected_icon, get_selected_icon, redraw_icon_row
    while True:
        btn = _wait_for_button()
        if btn == "left":
            set_selected_icon((get_selected_icon() - 1) % 3)
            play_sfx(_assets, "button_nav")
            redraw_icon_row()
        elif btn == "right":
            set_selected_icon((get_selected_icon() + 1) % 3)
            play_sfx(_assets, "button_nav")
            redraw_icon_row()
        elif btn == "select":
            play_sfx(_assets, "button_select")
            idx = get_selected_icon()
            if idx == 0:
                return "stats"
            if idx == 1:
                return "menu"
            return "gallery"
```

- [ ] **Step 9.9: Commit**

```
git add display.py input_handler.py
git commit -m "feat: add top bar (clock+weather), hygiene stat bar, activity busy screen, collectables gallery, 3-icon nav"
```

---

## Task 10: Main loop integration

**Files:**
- Modify: `main.py`

No automated tests for the game loop. Run the game after this task to verify.

- [ ] **Step 10.1: Update imports at top of `main.py`**

Add to the imports block:
```python
from weather import get_or_refresh_weather
from activities import (
    get_available_activities, start_activity,
    check_activity_complete, cancel_activity, get_task_remaining_seconds,
)
from collectables import apply_inventory, update_care_streak, award_activity_badge, check_milestones
```

Update display import to include new functions:
```python
from display import (
    init as display_init,
    render_state, render_stats_overlay, render_sleeping,
    render_menu, render_message, render_activity_busy,
    render_collectables_gallery, clear_screen,
)
```

- [ ] **Step 10.2: Replace the entire `main()` function**

```python
def main() -> None:
    config = _load_config()
    assets = load_all(config)
    display_init(config, assets)
    input_init(config, assets)

    S = get_strings()
    state = boot()
    foods            = load_foods()
    gifts            = load_gifts()
    traits           = load_traits()
    trivia_questions = load_trivia()
    last_tick        = datetime.now()

    while True:
        now     = datetime.now()
        elapsed = (now - last_tick).total_seconds()
        last_tick = now

        state.life_stage = get_life_stage(state.first_boot_date, now)
        get_or_refresh_weather(state, now)

        # ── sleeping ──────────────────────────────────────────────────────────
        if is_sleeping(now):
            apply_decay(state, elapsed, sleeping=True)
            save(state)
            render_sleeping()
            wait_for_any_key()
            continue

        # ── waking decay ──────────────────────────────────────────────────────
        was_locked = state.is_locked_out
        apply_decay(state, elapsed, sleeping=False)
        if not was_locked and state.is_locked_out:
            play_sfx(assets, "grumpy")

        # ── inventory auto-use ────────────────────────────────────────────────
        used_items = apply_inventory(state)
        save(state)

        # ── activity completion check ─────────────────────────────────────────
        if state.active_task:
            task_name = state.active_task
            completed = check_activity_complete(state, now)
            if completed:
                badge = award_activity_badge(state)
                new_collectables = check_milestones(state, now)
                if badge and badge not in new_collectables:
                    new_collectables = [badge] + new_collectables
                save(state)
                play_music(assets, "win_jingle")
                render_message(S["responses"]["activity_complete"].format(name=task_name))
                wait_for_any_key()
                for c in new_collectables:
                    render_message(S["responses"]["collectable_earned"].format(name=c))
                    wait_for_any_key()
                continue

        # ── care streak + milestone check (only when not on task) ─────────────
        if not state.active_task:
            update_care_streak(state, now)
            new_collectables = check_milestones(state, now)
            for c in new_collectables:
                save(state)
                render_message(S["responses"]["collectable_earned"].format(name=c))
                wait_for_any_key()

        # ── show any inventory-use messages ──────────────────────────────────
        for item_name in used_items:
            render_message(S["responses"]["inventory_used"].format(name=item_name))
            wait_for_any_key()

        save(state)

        # ── render ────────────────────────────────────────────────────────────
        if state.active_task:
            remaining = get_task_remaining_seconds(state, now)
            render_activity_busy(state, now, remaining)
        else:
            render_state(state, now)

        # ── icon navigation ───────────────────────────────────────────────────
        icon = get_icon_action()
        if icon == "stats":
            render_stats_overlay(state)
            wait_for_any_key()
            continue
        if icon == "gallery":
            render_collectables_gallery(state.player_collectables)
            wait_for_any_key()
            continue
        # icon == "menu" — fall through to action flow

        # ── action menu ───────────────────────────────────────────────────────
        actions = get_available_actions(state, now)
        if not actions:
            wait_for_any_key()
            continue

        render_menu(actions)
        choice = get_choice(actions)
        action = actions[choice]

        if action == S["actions"]["feed"]:
            food_options = [f["name"] for f in foods] + [S["actions"]["back"]]
            render_menu(food_options)
            idx = get_choice(food_options)
            if idx < len(foods):
                feed(state, foods[idx], traits)
                play_sfx(assets, "feed")
                render_message(S["responses"]["feed"].format(name=foods[idx]["name"]))

        elif action == S["actions"]["play"]:
            _run_minigame(state, traits, trivia_questions, assets)

        elif action == S["actions"]["sleep"]:
            render_message(S["responses"]["sleep"])
            save(state)

        elif action == S["actions"]["gift"]:
            gift_options = [g["name"] for g in gifts] + [S["actions"]["back"]]
            render_menu(gift_options)
            idx = get_choice(gift_options)
            if idx < len(gifts):
                give_gift(state, gifts[idx], traits)
                play_sfx(assets, "gift")
                if "effect" in gifts[idx]:
                    render_message(S["responses"]["gift_consumable"].format(name=gifts[idx]["name"]))
                else:
                    render_message(S["responses"]["gift"].format(name=gifts[idx]["name"]))

        elif action == S["actions"]["activities"]:
            available = get_available_activities(state, now)
            act_options = [a["name"] for a in available] + [S["actions"]["back"]]
            render_menu(act_options)
            idx = get_choice(act_options)
            if idx < len(available):
                start_activity(state, available[idx], now)
                render_message(S["responses"]["activity_start"].format(
                    name=available[idx]["name"],
                    minutes=available[idx]["duration_minutes"],
                ))

        elif action == S["actions"]["cancel_activity"]:
            cancel_activity(state)
            render_message(S["responses"]["activity_cancel"])

        elif action == S["actions"]["apologize"]:
            state, result = apologize(state, now)
            if result == "accepted":
                play_sfx(assets, "apology")
                render_message(traits.get("apology_response", "Fine..."))
            else:
                render_message(result)

        wait_for_any_key()
        save(state)
```

- [ ] **Step 10.3: Run full test suite**

```
pytest tests/ -q --tb=short
```
Expected: all pass.

- [ ] **Step 10.4: Start the game and verify visually**

```
python main.py
```

Check:
- Top bar shows current time (HH:MM) and weather label on first boot
- Stats overlay (Select on Stats icon) shows 5 bars including Hygiene
- Three icons in the bottom row: Stats | Menu | Colección
- Collection icon opens the gallery with all collectables as `???`
- Menu shows: Dar de comer, Jugar mini-juego, Poner a dormir, Dar regalo, Actividades
- Actividades sub-menu shows Sport, Skincare, Studying, Nap + 1 weather activity
- Starting an activity shows the busy countdown screen
- Giving a functional gift shows the consumable message

- [ ] **Step 10.5: Commit**

```
git add main.py
git commit -m "feat: integrate weather, activities, collectables, and gift inventory into main game loop"
```

---

## Final verification

- [ ] Run full test suite one last time:

```
pytest tests/ -v --tb=short
```
Expected: all pass, 0 failures.

- [ ] Smoke-test save migration: copy an old save file to `~/.evagotchi/save.json`, run the game, confirm it boots without errors and defaults hygiene to 100.
