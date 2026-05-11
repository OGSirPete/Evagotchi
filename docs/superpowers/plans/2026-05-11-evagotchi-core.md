# Evagotchi Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a terminal-based Tamagotchi featuring a digital Eva — with real-time stat decay, life stages, mini-games, and data-driven content — running on Python 3.10+ from any machine.

**Architecture:** Eight focused modules communicate through well-defined interfaces. All game content lives in JSON data files. `display.py` and `input_handler.py` are thin stubs that will be swapped for LCD/button implementations in a future update without touching any other file.

**Tech Stack:** Python 3.10+, pytest, stdlib only (json, datetime, pathlib, time, random, os, unittest.mock)

---

## File Map

| File | Responsibility |
|------|----------------|
| `eva.py` | `EvaState` dataclass + `LifeStage` enum — pure data, no logic |
| `events.py` | Stat decay engine, sleep window check, life stage progression |
| `persistence.py` | Save/load `EvaState` to a local JSON file; apply offline time delta on load |
| `actions.py` | All player interactions + JSON data file loaders |
| `minigames.py` | Reaction game, Trivia, Rock-Paper-Scissors — each returns `bool` (won) |
| `display.py` | Render Eva's state and menus to the terminal |
| `input_handler.py` | Numbered menu input — returns 0-based index |
| `main.py` | Game loop: tick → render → input → action → save |
| `data/foods.json` | Food items |
| `data/gifts.json` | Gift items |
| `data/traits.json` | Eva's personality preferences |
| `data/trivia.json` | Trivia questions |
| `conftest.py` | Makes project root importable from `tests/` |
| `tests/test_eva.py` | Tests for EvaState defaults |
| `tests/test_events.py` | Tests for decay, sleep window, life stage |
| `tests/test_actions.py` | Tests for all player actions |
| `tests/test_minigames.py` | Tests for all three mini-games (mocked I/O) |
| `tests/test_persistence.py` | Tests for save/load roundtrip |
| `requirements.txt` | `pytest>=7.0` |

---

## Task 1: Project Scaffold

**Files:**
- Create: `requirements.txt`
- Create: `conftest.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create `requirements.txt`**

```
pytest>=7.0
```

- [ ] **Step 2: Create `conftest.py`** at project root (makes source importable from tests)

```python
```
(empty file — pytest automatically adds its directory to `sys.path`)

- [ ] **Step 3: Create `tests/__init__.py`**

```python
```
(empty file)

- [ ] **Step 4: Install dependencies**

Run: `pip install -r requirements.txt`

Expected: `Successfully installed pytest-...`

- [ ] **Step 5: Verify pytest collects nothing yet**

Run: `pytest --collect-only`

Expected: `no tests ran`

- [ ] **Step 6: Init git and commit**

```bash
git init
git add requirements.txt conftest.py tests/
git commit -m "chore: project scaffold"
```

---

## Task 2: Eva State Model

**Files:**
- Create: `eva.py`
- Create: `tests/test_eva.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_eva.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

Run: `pytest tests/test_eva.py -v`

Expected: `ERROR` — `ModuleNotFoundError: No module named 'eva'`

- [ ] **Step 3: Implement `eva.py`**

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
    life_stage: LifeStage = LifeStage.BABY
    is_locked_out: bool = False
    first_boot_date: str = ""   # ISO date "YYYY-MM-DD"
    last_saved_at: str = ""     # ISO datetime "YYYY-MM-DDTHH:MM:SS"
    last_apology_at: str = ""   # ISO datetime, empty = never attempted
```

- [ ] **Step 4: Run tests to confirm they pass**

Run: `pytest tests/test_eva.py -v`

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add eva.py tests/test_eva.py
git commit -m "feat: EvaState model and LifeStage enum"
```

---

## Task 3: Events Engine

**Files:**
- Create: `events.py`
- Create: `tests/test_events.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_events.py`:

```python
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
    state = EvaState(hunger=0.0, happiness=0.0, energy=0.0)
    apply_decay(state, 99999, sleeping=False)
    assert state.hunger == 0.0
    assert state.happiness == 0.0
    assert state.energy == 0.0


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
```

- [ ] **Step 2: Run tests to confirm they fail**

Run: `pytest tests/test_events.py -v`

Expected: `ERROR` — `ModuleNotFoundError: No module named 'events'`

- [ ] **Step 3: Implement `events.py`**

```python
from __future__ import annotations

from datetime import datetime, date

from eva import EvaState, LifeStage

# Decay rates (units per second)
_HUNGER_DECAY_PS = 100.0 / (4 * 3600)       # zero in 4 h
_HAPPINESS_DECAY_PS = 100.0 / (6 * 3600)    # zero in 6 h
_ENERGY_DECAY_PS = 100.0 / (10 * 3600)      # zero in 10 waking h
_ENERGY_RECHARGE_PS = 100.0 / (10 * 3600)   # full in 10 h sleep
_HEALTH_DECAY_PS = 1.0 / 60                 # -1 per minute per zero stat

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
    if sleeping:
        state.energy = min(100.0, state.energy + _ENERGY_RECHARGE_PS * elapsed_seconds)
        return

    mult = 0.5 if state.life_stage == LifeStage.BABY else 1.0

    state.hunger = max(0.0, state.hunger - _HUNGER_DECAY_PS * mult * elapsed_seconds)
    state.happiness = max(0.0, state.happiness - _HAPPINESS_DECAY_PS * mult * elapsed_seconds)
    state.energy = max(0.0, state.energy - _ENERGY_DECAY_PS * mult * elapsed_seconds)

    zero_count = (1 if state.hunger == 0.0 else 0) + (1 if state.energy == 0.0 else 0)
    if zero_count > 0:
        state.health = max(0.0, state.health - _HEALTH_DECAY_PS * zero_count * elapsed_seconds)

    if state.health <= 0.0 and not state.is_locked_out:
        state.is_locked_out = True
```

- [ ] **Step 4: Run tests to confirm they pass**

Run: `pytest tests/test_events.py -v`

Expected: `18 passed`

- [ ] **Step 5: Commit**

```bash
git add events.py tests/test_events.py
git commit -m "feat: decay engine, sleep window, life stage progression"
```

---

## Task 4: Persistence

**Files:**
- Create: `persistence.py`
- Create: `tests/test_persistence.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_persistence.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

Run: `pytest tests/test_persistence.py -v`

Expected: `ERROR` — `ModuleNotFoundError: No module named 'persistence'`

- [ ] **Step 3: Implement `persistence.py`**

```python
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from eva import EvaState, LifeStage

DEFAULT_SAVE_PATH = Path.home() / ".evagotchi" / "save.json"


def save(state: EvaState, path: Path = DEFAULT_SAVE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "hunger": state.hunger,
        "happiness": state.happiness,
        "energy": state.energy,
        "health": state.health,
        "life_stage": state.life_stage.value,
        "is_locked_out": state.is_locked_out,
        "first_boot_date": state.first_boot_date,
        "last_saved_at": datetime.now().isoformat(timespec="seconds"),
        "last_apology_at": state.last_apology_at,
    }
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load(path: Path = DEFAULT_SAVE_PATH) -> tuple[EvaState, datetime]:
    data = json.loads(path.read_text(encoding="utf-8"))
    state = EvaState(
        hunger=data["hunger"],
        happiness=data["happiness"],
        energy=data["energy"],
        health=data["health"],
        life_stage=LifeStage(data["life_stage"]),
        is_locked_out=data["is_locked_out"],
        first_boot_date=data["first_boot_date"],
        last_saved_at=data["last_saved_at"],
        last_apology_at=data.get("last_apology_at", ""),
    )
    last_saved = datetime.fromisoformat(data["last_saved_at"])
    return state, last_saved


def is_save_present(path: Path = DEFAULT_SAVE_PATH) -> bool:
    return path.exists()
```

- [ ] **Step 4: Run tests to confirm they pass**

Run: `pytest tests/test_persistence.py -v`

Expected: `9 passed`

- [ ] **Step 5: Commit**

```bash
git add persistence.py tests/test_persistence.py
git commit -m "feat: save/load persistence with offline delta support"
```

---

## Task 5: Data Files

**Files:**
- Create: `data/foods.json`
- Create: `data/gifts.json`
- Create: `data/traits.json`
- Create: `data/trivia.json`

- [ ] **Step 1: Create `data/foods.json`**

```json
[
  {
    "name": "Strawberry",
    "hunger_restore": 20,
    "happiness_modifier": 10,
    "health_modifier": 2,
    "description": "Fresh and sweet. Eva loves these."
  },
  {
    "name": "Pizza",
    "hunger_restore": 40,
    "happiness_modifier": 5,
    "health_modifier": -2,
    "description": "Cheesy and filling."
  },
  {
    "name": "Salad",
    "hunger_restore": 15,
    "happiness_modifier": -5,
    "health_modifier": 5,
    "description": "Healthy but boring."
  }
]
```

- [ ] **Step 2: Create `data/gifts.json`**

```json
[
  {
    "name": "Plushie",
    "happiness_boost": 25,
    "description": "A soft toy. She loves it."
  },
  {
    "name": "Flowers",
    "happiness_boost": 20,
    "description": "A little bouquet."
  }
]
```

- [ ] **Step 3: Create `data/traits.json`**

```json
{
  "food_preferences": {
    "Strawberry": 10
  },
  "gift_preferences": {
    "Plushie": 5
  },
  "rps_bias": "scissors",
  "apology_response": "Fine... but don't let it happen again."
}
```

- [ ] **Step 4: Create `data/trivia.json`**

```json
[
  {
    "question": "What is Eva's favourite colour?",
    "options": ["Red", "Blue", "Green", "Purple"],
    "correct": "Purple"
  },
  {
    "question": "What is Eva's favourite food?",
    "options": ["Pizza", "Sushi", "Strawberry", "Pasta"],
    "correct": "Strawberry"
  }
]
```

- [ ] **Step 5: Commit**

```bash
git add data/
git commit -m "feat: seed data files (foods, gifts, traits, trivia)"
```

---

## Task 6: Actions

**Files:**
- Create: `actions.py`
- Create: `tests/test_actions.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_actions.py`:

```python
from datetime import datetime, timedelta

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
    from unittest.mock import patch
    from datetime import datetime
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
```

- [ ] **Step 2: Run tests to confirm they fail**

Run: `pytest tests/test_actions.py -v`

Expected: `ERROR` — `ModuleNotFoundError: No module named 'actions'`

- [ ] **Step 3: Implement `actions.py`**

```python
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from eva import EvaState
from events import is_sleeping

DATA_DIR = Path(__file__).parent / "data"
APOLOGY_COOLDOWN_SECONDS = 60


def load_foods() -> list[dict]:
    return json.loads((DATA_DIR / "foods.json").read_text(encoding="utf-8"))


def load_gifts() -> list[dict]:
    return json.loads((DATA_DIR / "gifts.json").read_text(encoding="utf-8"))


def load_traits() -> dict:
    return json.loads((DATA_DIR / "traits.json").read_text(encoding="utf-8"))


def load_trivia() -> list[dict]:
    return json.loads((DATA_DIR / "trivia.json").read_text(encoding="utf-8"))


def feed(state: EvaState, food: dict, traits: dict) -> None:
    bonus = traits.get("food_preferences", {}).get(food["name"], 0)
    state.hunger = min(100.0, state.hunger + food["hunger_restore"])
    state.happiness = min(100.0, state.happiness + food.get("happiness_modifier", 0) + bonus)
    state.health = min(100.0, state.health + food.get("health_modifier", 0))


def give_gift(state: EvaState, gift: dict, traits: dict) -> None:
    bonus = traits.get("gift_preferences", {}).get(gift["name"], 0)
    state.happiness = min(100.0, state.happiness + gift["happiness_boost"] + bonus)


def apply_minigame_result(state: EvaState, won: bool) -> None:
    if won:
        state.happiness = min(100.0, state.happiness + 15)
        state.energy = min(100.0, state.energy + 5)
    else:
        state.happiness = min(100.0, state.happiness + 5)


def apologize(state: EvaState, now: datetime) -> tuple[EvaState, str]:
    if not state.is_locked_out:
        return state, "Eva isn't upset right now."

    if state.last_apology_at:
        elapsed = (now - datetime.fromisoformat(state.last_apology_at)).total_seconds()
        if elapsed < APOLOGY_COOLDOWN_SECONDS:
            remaining = int(APOLOGY_COOLDOWN_SECONDS - elapsed)
            return state, f"Eva needs {remaining}s before she's ready to hear it."

    state.last_apology_at = now.isoformat(timespec="seconds")
    state.is_locked_out = False
    state.health = 20.0
    return state, "accepted"


def get_available_actions(state: EvaState, now: datetime) -> list[str]:
    if is_sleeping(now):
        return []
    if state.is_locked_out:
        return ["Apologize"]
    return ["Feed", "Play mini-game", "Put to sleep", "Give gift"]
```

- [ ] **Step 4: Run tests to confirm they pass**

Run: `pytest tests/test_actions.py -v`

Expected: `17 passed`

- [ ] **Step 5: Commit**

```bash
git add actions.py tests/test_actions.py
git commit -m "feat: player actions (feed, gift, apologize) and data loaders"
```

---

## Task 7: Mini-Games

**Files:**
- Create: `minigames.py`
- Create: `tests/test_minigames.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_minigames.py`:

```python
from unittest.mock import patch

from eva import LifeStage
from minigames import play_reaction_game, play_trivia, play_rps


# --- Trivia ---

def test_trivia_correct_answer_wins():
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "B"}]
    with patch("builtins.input", return_value="2"):
        assert play_trivia(questions) is True


def test_trivia_wrong_answer_loses():
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "B"}]
    with patch("builtins.input", return_value="1"):
        assert play_trivia(questions) is False


def test_trivia_invalid_input_loses():
    questions = [{"question": "Q?", "options": ["A", "B", "C"], "correct": "B"}]
    with patch("builtins.input", return_value="99"):
        assert play_trivia(questions) is False


def test_trivia_empty_list_returns_false():
    assert play_trivia([]) is False


# --- Rock-Paper-Scissors ---

def test_rps_player_wins():
    # player picks rock 3x, Eva always picks scissors
    with patch("random.choices", side_effect=[["scissors"]] * 3):
        with patch("builtins.input", side_effect=["rock", "rock", "rock"]):
            assert play_rps("rock") is True


def test_rps_eva_wins():
    # player picks rock 3x, Eva always picks paper
    with patch("random.choices", side_effect=[["paper"]] * 3):
        with patch("builtins.input", side_effect=["rock", "rock", "rock"]):
            assert play_rps("rock") is False


def test_rps_invalid_input_counts_as_loss():
    # player types garbage all 3 rounds, Eva wins
    with patch("random.choices", side_effect=[["rock"]] * 3):
        with patch("builtins.input", side_effect=["banana", "banana", "banana"]):
            assert play_rps("rock") is False


# --- Reaction game ---

def test_reaction_game_win_when_fast():
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 1.0]):  # 1s reaction
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.TEEN) is True


def test_reaction_game_loss_when_slow():
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 5.0]):  # 5s = too slow
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.TEEN) is False


def test_reaction_game_baby_has_looser_threshold():
    # Baby threshold is 3.0s; 2.5s should be a win for Baby but tight for Teen
    with patch("random.uniform", return_value=1.0):
        with patch("time.sleep"):
            with patch("time.time", side_effect=[0.0, 2.5]):
                with patch("builtins.input", return_value=""):
                    assert play_reaction_game(LifeStage.BABY) is True
```

- [ ] **Step 2: Run tests to confirm they fail**

Run: `pytest tests/test_minigames.py -v`

Expected: `ERROR` — `ModuleNotFoundError: No module named 'minigames'`

- [ ] **Step 3: Implement `minigames.py`**

```python
from __future__ import annotations

import random
import time

from eva import LifeStage

_REACTION_THRESHOLD = {
    LifeStage.BABY: 3.0,
    LifeStage.TEEN: 2.0,
    LifeStage.ADULT: 2.0,
}

_WINS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
_CHOICES = ["rock", "paper", "scissors"]


def play_reaction_game(life_stage: LifeStage) -> bool:
    threshold = _REACTION_THRESHOLD[life_stage]
    delay = random.uniform(1.0, 3.0)
    print("\nGet ready...", flush=True)
    time.sleep(delay)
    print(">>> PRESS ENTER NOW! <<<", flush=True)
    start = time.time()
    input()
    elapsed = time.time() - start
    won = elapsed <= threshold
    print(f"  Time: {elapsed:.2f}s  ({'WIN! 🎉' if won else 'TOO SLOW 😔'})")
    return won


def play_trivia(questions: list[dict]) -> bool:
    if not questions:
        print("  No trivia questions available.")
        return False
    q = random.choice(questions)
    print(f"\n  {q['question']}")
    for i, opt in enumerate(q["options"], 1):
        print(f"    {i}. {opt}")
    answer = input("  Your answer (number): ").strip()
    try:
        chosen = q["options"][int(answer) - 1]
    except (ValueError, IndexError):
        print("  Invalid choice. Eva sighs.")
        return False
    won = chosen == q["correct"]
    print("  Correct! 🎉" if won else f"  Wrong. It was: {q['correct']}")
    return won


def play_rps(rps_bias: str) -> bool:
    print("\n  Rock, Paper, Scissors — best of 3!")
    weights = [1, 1, 1]
    if rps_bias in _CHOICES:
        weights[_CHOICES.index(rps_bias)] = 3

    player_wins = 0
    eva_wins = 0

    for round_num in range(1, 4):
        if player_wins == 2 or eva_wins == 2:
            break
        raw = input(f"  Round {round_num} — your move (rock/paper/scissors): ").strip().lower()
        if raw not in _CHOICES:
            print("  Invalid move. Eva wins this round.")
            eva_wins += 1
            continue
        eva_move = random.choices(_CHOICES, weights=weights)[0]
        print(f"  Eva chose: {eva_move}")
        if raw == eva_move:
            print("  Tie!")
        elif _WINS[raw] == eva_move:
            print("  You win this round!")
            player_wins += 1
        else:
            print("  Eva wins this round!")
            eva_wins += 1

    won = player_wins > eva_wins
    print("  You won! Eva is happy. 🎉" if won else "  Eva wins! She's smug. 😏")
    return won
```

- [ ] **Step 4: Run tests to confirm they pass**

Run: `pytest tests/test_minigames.py -v`

Expected: `11 passed`

- [ ] **Step 5: Commit**

```bash
git add minigames.py tests/test_minigames.py
git commit -m "feat: three mini-games (reaction, trivia, RPS)"
```

---

## Task 8: Display

**Files:**
- Create: `display.py`

No unit tests for display — it is pure terminal output with no return values. Visual correctness is verified by running the game.

- [ ] **Step 1: Implement `display.py`**

```python
from __future__ import annotations

import os

from eva import EvaState, LifeStage

_STAGE_ART = {
    LifeStage.BABY:  "(˘³˘)♡",
    LifeStage.TEEN:  "(◠‿◠)✌",
    LifeStage.ADULT: "♡(˘▽˘)♡",
}
_GRUMPY_ART = "(╯°□°）╯"
_BAR_WIDTH = 15


def _bar(value: float) -> str:
    filled = int((max(0.0, min(100.0, value)) / 100.0) * _BAR_WIDTH)
    return "█" * filled + "░" * (_BAR_WIDTH - filled)


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def render_state(state: EvaState) -> None:
    clear_screen()
    art = _GRUMPY_ART if state.is_locked_out else _STAGE_ART[state.life_stage]
    stage = state.life_stage.value.capitalize()
    print(f"\n  ╔══════════════════════════╗")
    print(f"  ║        E V A G O T C H I ║")
    print(f"  ║     {art:^20}  ║")
    print(f"  ║  Stage: {stage:<17}  ║")
    print(f"  ╠══════════════════════════╣")
    print(f"  ║ Hunger    [{_bar(state.hunger)}] {int(state.hunger):3d} ║")
    print(f"  ║ Happiness [{_bar(state.happiness)}] {int(state.happiness):3d} ║")
    print(f"  ║ Energy    [{_bar(state.energy)}] {int(state.energy):3d} ║")
    print(f"  ║ Health    [{_bar(state.health)}] {int(state.health):3d} ║")
    print(f"  ╚══════════════════════════╝")
    if state.is_locked_out:
        print("\n  Eva is GRUMPY. She won't talk to you.")
        print("  You need to apologize.\n")


def render_sleeping() -> None:
    clear_screen()
    print("\n  ╔══════════════════════════╗")
    print("  ║        E V A G O T C H I ║")
    print("  ║     ( ᴗ˳ᴗ) 💤            ║")
    print("  ║   Eva is sleeping...     ║")
    print("  ║   Come back at 8 AM.     ║")
    print("  ╚══════════════════════════╝\n")


def render_menu(options: list[str]) -> None:
    print("\n  What do you want to do?")
    for i, opt in enumerate(options, 1):
        print(f"    {i}. {opt}")
    print()


def render_message(msg: str) -> None:
    print(f'\n  Eva: "{msg}"\n')
```

- [ ] **Step 2: Commit**

```bash
git add display.py
git commit -m "feat: terminal display renderer"
```

---

## Task 9: Input Handler

**Files:**
- Create: `input_handler.py`

- [ ] **Step 1: Implement `input_handler.py`**

```python
from __future__ import annotations


def get_choice(options: list[str]) -> int:
    """Show a numbered prompt and return the 0-based index of the user's choice."""
    while True:
        raw = input("  Enter number: ").strip()
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(options):
                return idx
        print(f"  Please enter a number between 1 and {len(options)}.")


def wait_for_any_key() -> None:
    input("  Press Enter to continue...")
```

- [ ] **Step 2: Commit**

```bash
git add input_handler.py
git commit -m "feat: numbered menu input handler"
```

---

## Task 10: Main Game Loop

**Files:**
- Create: `main.py`

- [ ] **Step 1: Implement `main.py`**

```python
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from eva import EvaState
from events import is_sleeping, get_life_stage, apply_decay
from persistence import save, load, is_save_present, DEFAULT_SAVE_PATH
from actions import (
    load_foods, load_gifts, load_traits, load_trivia,
    feed, give_gift, apply_minigame_result, apologize, get_available_actions,
)
from minigames import play_reaction_game, play_trivia, play_rps
from display import render_state, render_menu, render_message, render_sleeping
from input_handler import get_choice, wait_for_any_key


def boot() -> EvaState:
    """Load or create Eva's state. Apply offline decay on load."""
    if is_save_present():
        state, last_saved = load()
        now = datetime.now()
        elapsed = (now - last_saved).total_seconds()
        apply_decay(state, elapsed, sleeping=is_sleeping(now))
        state.life_stage = get_life_stage(state.first_boot_date, now)
        return state
    state = EvaState(first_boot_date=datetime.now().date().isoformat())
    save(state)
    return state


def _run_minigame(state: EvaState, traits: dict, trivia_questions: list[dict]) -> None:
    options = ["Reaction game", "Trivia", "Rock-Paper-Scissors", "Back"]
    render_menu(options)
    choice = get_choice(options)
    if choice == 3:
        return
    if choice == 0:
        won = play_reaction_game(state.life_stage)
    elif choice == 1:
        won = play_trivia(trivia_questions)
    else:
        won = play_rps(traits.get("rps_bias", "rock"))
    apply_minigame_result(state, won)


def main() -> None:
    state = boot()
    foods = load_foods()
    gifts = load_gifts()
    traits = load_traits()
    trivia_questions = load_trivia()
    last_tick = datetime.now()

    while True:
        now = datetime.now()
        elapsed = (now - last_tick).total_seconds()
        last_tick = now

        state.life_stage = get_life_stage(state.first_boot_date, now)

        if is_sleeping(now):
            apply_decay(state, elapsed, sleeping=True)
            save(state)
            render_sleeping()
            wait_for_any_key()
            continue

        apply_decay(state, elapsed, sleeping=False)
        save(state)

        render_state(state)
        actions = get_available_actions(state, now)

        if not actions:
            wait_for_any_key()
            continue

        render_menu(actions)
        choice = get_choice(actions)
        action = actions[choice]

        if action == "Feed":
            food_options = [f["name"] for f in foods] + ["Back"]
            render_menu(food_options)
            idx = get_choice(food_options)
            if idx < len(foods):
                feed(state, foods[idx], traits)
                render_message(f"Mmmm, {foods[idx]['name']}!")

        elif action == "Play mini-game":
            _run_minigame(state, traits, trivia_questions)

        elif action == "Put to sleep":
            render_message("Good night... 💤")
            save(state)

        elif action == "Give gift":
            gift_options = [g["name"] for g in gifts] + ["Back"]
            render_menu(gift_options)
            idx = get_choice(gift_options)
            if idx < len(gifts):
                give_gift(state, gifts[idx], traits)
                render_message(f"Oh, {gifts[idx]['name']}! Thank you! 🎁")

        elif action == "Apologize":
            state, result = apologize(state, now)
            if result == "accepted":
                render_message(traits.get("apology_response", "Fine..."))
            else:
                render_message(result)

        wait_for_any_key()
        save(state)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add main.py
git commit -m "feat: main game loop"
```

---

## Task 11: Full Test Suite + Smoke Test

- [ ] **Step 1: Run the full test suite**

Run: `pytest -v`

Expected: all tests pass. Count should be: 5 + 18 + 9 + 17 + 11 = **60 passed**

- [ ] **Step 2: Smoke test — launch the game**

Run: `python main.py`

Expected:
- Eva's stat display renders in the terminal
- Numbered menu appears with Feed / Play mini-game / Put to sleep / Give gift
- Selecting Feed → shows food list → selecting a food updates Hunger
- Press Enter to continue returns to the main screen
- Stats reflect the change

- [ ] **Step 3: Final commit**

```bash
git add .
git commit -m "feat: evagotchi v1 complete — terminal game with real-time decay, life stages, mini-games"
```

---

## Adding Eva-Specific Content Later

To add new foods, gifts, or trivia — no code changes needed:

- **New food:** Add a JSON object to `data/foods.json` with `name`, `hunger_restore`, `happiness_modifier`, `health_modifier`, `description`
- **New gift:** Add to `data/gifts.json` with `name`, `happiness_boost`, `description`
- **New trivia:** Add to `data/trivia.json` with `question`, `options` (array), `correct`
- **Eva's preferences:** Update `data/traits.json` — add the food/gift name and a bonus value under `food_preferences` or `gift_preferences`
