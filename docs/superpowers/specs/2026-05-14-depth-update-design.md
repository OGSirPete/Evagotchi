# Evagotchi Depth Update — Design Spec

**Date:** 2026-05-14  
**Status:** Approved

---

## Problem & Goal

The game currently has four stat bars (hunger, happiness, energy, health) and four actions (feed, play, sleep, gift). Depth and replayability are limited: gifts are single-use happiness boosts, there are no time-based activities, no weather variety, and no reason for the player to return other than avoiding decay.

This update adds a clock, a weather system, timed self-care activities, a hygiene stat, a reworked gift system with functional consumables, and a collectable gifting system from Eva to the player.

---

## Architecture Approach

**Flat EvaState extension + new focused modules.** New fields are added directly to `EvaState`. New behavior goes into dedicated modules (`weather.py`, `activities.py`, `collectables.py`). This mirrors the existing pattern: `eva.py` owns state, standalone modules own behavior. Persistence changes are additive and backwards-compatible (missing keys load with defaults).

---

## Section 1: State & Data Model

### New fields in `EvaState` (`eva.py`)

```python
hygiene: float = 100.0
weather: str = ""                # "sunny" | "rainy" | "cloudy" | "stormy" | "snowy"
weather_date: str = ""           # ISO date — refreshed at midnight
active_task: str = ""            # empty = free; activity name when busy
active_task_end: str = ""        # ISO datetime when task completes
player_inventory: list           # functional gifts waiting to auto-trigger (list of str names)
active_task_rewards: dict        # rewards to apply on completion (snapshot at start time)
player_collectables: list        # gift names Eva has given the player (list of str)
care_streak: int = 0             # consecutive days with all stats healthy at some point
last_streak_date: str = ""       # ISO date of last streak increment
gifts_given_names: list          # names of distinct gifts the player has given Eva (for milestone)
```

`player_inventory`, `active_task_rewards`, `player_collectables`, and `gifts_given_names` are stored as JSON arrays/objects in `save.json`. All new keys load with safe defaults when missing (backwards compatibility).

---

## Section 2: Clock & Weather Display

### Clock

A top header bar is added to the main screen in `display.py`. It shows the real-time clock in `HH:MM` format and the current weather label + emoji, rendered each frame from `datetime.now()`.

Layout: `[  ☀ Sunny          17:09  ]` — left-aligned weather, right-aligned clock.

### Weather module (`weather.py`)

```python
WEATHER_TYPES = ["sunny", "rainy", "cloudy", "stormy", "snowy"]

def get_or_refresh_weather(state: EvaState, now: datetime) -> str:
    """Returns today's weather. Re-rolls if weather_date != today."""
```

- On boot and each tick, `get_or_refresh_weather` is called.
- If `state.weather_date != now.date().isoformat()`, a new weather is randomly chosen, saved to state, and `weather_date` updated.
- Weather persists across game sessions for the same real day.

### Weather-exclusive interactions

Each weather type unlocks exactly one activity that only appears in the Activities menu that day:

| Weather | Exclusive Activity | Rewards |
|---|---|---|
| ☀ Sunny | Go to the park 🌳 | +20 happiness, +10 health |
| 🌧 Rainy | Watch a movie 🎬 | +20 happiness, +15 energy |
| ☁ Cloudy | Take a walk 🚶 | +10 health, +10 hygiene |
| ⛈ Stormy | Stay in & read 📖 | +20 happiness |
| 🌨 Snowy | Build a snowman ⛄ | +20 happiness, +10 energy |

---

## Section 3: Hygiene Stat

### Decay (`events.py`)

```python
_HYGIENE_DECAY_PS = 100.0 / (8 * 3600)   # zero in 8 waking hours
```

Hygiene decays only during waking hours (like hunger). It does **not** recharge during sleep.

### Low hygiene effect

If `hygiene < 20`, the happiness decay multiplier increases by 1.5× (on top of the existing life-stage multiplier). This creates a meaningful feedback loop without adding a second health bar.

### Sport penalty

When Eva completes a sport activity, hygiene is reduced by 10 (sweat). This is encoded in the activity's reward entry as `"hygiene": -10`.

### Display

A 5th stat bar is added to `render_stats_overlay`. Color: `(100, 220, 180)` (teal/mint). Label: localized `"stat_hygiene"` key in `strings.json`.

---

## Section 4: Timed Activities System

### New module (`activities.py`)

```python
def load_activities() -> list[dict]: ...
def get_available_activities(state: EvaState, now: datetime) -> list[dict]:
    """Returns always-available activities + the weather-exclusive one for today."""

def start_activity(state: EvaState, activity: dict, now: datetime) -> None:
    """Sets active_task, active_task_end, active_task_rewards on state."""

def check_activity_complete(state: EvaState, now: datetime) -> bool:
    """Returns True and applies rewards if task is done. Clears task fields."""

def cancel_activity(state: EvaState) -> None:
    """Clears task fields. No reward applied."""

def get_task_remaining_seconds(state: EvaState, now: datetime) -> float:
    """Returns seconds until active_task_end."""
```

### Data file (`data/activities.json`)

```json
[
  {"name": "Sport",    "key": "sport",    "duration_minutes": 60, "always": true,  "rewards": {"health": 15, "hygiene": -10}},
  {"name": "Skincare", "key": "skincare", "duration_minutes": 30, "always": true,  "rewards": {"hygiene": 25, "happiness": 5}},
  {"name": "Studying", "key": "studying", "duration_minutes": 60, "always": true,  "rewards": {"happiness": 15}},
  {"name": "Nap",      "key": "nap",      "duration_minutes": 45, "always": true,  "rewards": {"energy": 20}},
  {"name": "Go to the park",    "key": "park",     "duration_minutes": 45, "always": false, "weather": "sunny",   "rewards": {"happiness": 20, "health": 10}},
  {"name": "Watch a movie",     "key": "movie",    "duration_minutes": 90, "always": false, "weather": "rainy",   "rewards": {"happiness": 20, "energy": 15}},
  {"name": "Take a walk",       "key": "walk",     "duration_minutes": 30, "always": false, "weather": "cloudy",  "rewards": {"health": 10, "hygiene": 10}},
  {"name": "Stay in & read",    "key": "read",     "duration_minutes": 60, "always": false, "weather": "stormy",  "rewards": {"happiness": 20}},
  {"name": "Build a snowman",   "key": "snowman",  "duration_minutes": 45, "always": false, "weather": "snowy",   "rewards": {"happiness": 20, "energy": 10}}
]
```

### Game loop integration (`main.py`)

Each tick:
1. `check_activity_complete(state, now)` is called before other actions. If it returns `True`, rewards are shown and Eva's happy animation plays.
2. If `state.active_task` is set, `get_available_actions` returns only `["Cancel activity"]`.
3. "Activities" is added to the normal action list (alongside feed, play, sleep, gift).
4. Activities are only available during waking hours.

### UI

While busy: main screen shows Eva's idle animation, a centered countdown in `MM:SS` format, the activity name, and a "Cancel" button. Cancelling shows a short message and returns to normal.

---

## Section 5: Gift System Rework

### Two gift types (`data/gifts.json`)

Gifts have an optional `"effect"` field. If absent → passive (existing behavior). If present → functional/consumable.

```json
[
  {"name": "Hello Kitty plush", "happiness_boost": 25, "description": "..."},
  {"name": "Flowers",           "happiness_boost": 20, "description": "..."},
  {"name": "Vitamins",          "happiness_boost": 0,  "health_boost": 15, "description": "..."},

  {"name": "Perfume",      "happiness_boost": 5, "description": "...", "effect": {"stat": "hygiene",   "amount": 25, "trigger_below": 30}},
  {"name": "Bubble bath",  "happiness_boost": 5, "description": "...", "effect": {"stat": "hygiene",   "amount": 40, "trigger_below": 20}},
  {"name": "Energy drink", "happiness_boost": 0, "description": "...", "effect": {"stat": "energy",    "amount": 30, "trigger_below": 25}},
  {"name": "Chocolate",    "happiness_boost": 5, "description": "...", "effect": {"stat": "happiness", "amount": 20, "trigger_below": 30}},
  {"name": "Protein bar",  "happiness_boost": 0, "description": "...", "effect": {"stat": "hunger",    "amount": 20, "trigger_below": 30}}
]
```

### Logic (`actions.py`)

`give_gift` is updated:
- If gift has `"effect"`: gift name is appended to `state.player_inventory`. Immediate small happiness boost (if `happiness_boost > 0`).
- If no `"effect"`: existing behavior (immediate stat boosts).
- Gift name is added to `state.gifts_given_names` (deduped) for milestone tracking.

### Auto-use tick (`collectables.py`)

Each game tick, after decay is applied:
```python
def apply_inventory(state: EvaState) -> list[str]:
    """Auto-uses inventory items whose trigger condition is met. Returns list of used item names."""
```

Returns used item names so `main.py` can display a short message ("Eva used her Perfume! ✨").

---

## Section 6: Eva's Gift Collectables

### Collectable module (`collectables.py`)

```python
def check_milestones(state: EvaState, now: datetime) -> list[str]:
    """Returns list of new collectable names earned since last check. Mutates state."""
```

Milestones are checked each tick. Once awarded, they are never re-awarded (checked against `player_collectables`).

### Milestone table

| Condition | Collectable |
|---|---|
| care_streak ≥ 3 | 💌 Handwritten Note |
| care_streak ≥ 7 | 🎀 Ribbon |
| All stats ≥ 80 at same time | 🌟 Gold Star |
| First timed activity completed | 🏅 Activity Badge |
| 5+ distinct gifts given to Eva | 🪞 Little Mirror |
| Eva reaches Adult life stage | 🎂 Birthday Cake Drawing |
| All stats at 100 simultaneously | 💎 Crystal |

### Care streak logic

Each day, at the first tick after midnight, if all stats were ≥ 50 at some point during the previous day (approximated: all stats ≥ 50 at tick time), increment `care_streak` and update `last_streak_date`. If any stat was 0 that day (detected by health penalty or locked-out state), streak resets to 0.

### Gallery screen (`display.py`)

`render_collectables_gallery(collectables: list[str])` — new render function. Draws a grid of collectables: earned ones show name + emoji, unearned ones show a `?` silhouette. Accessible via the third icon in the icon row.

The icon row currently supports 2 icons (Stats, Menu). A third icon "Collection" is added: `_selected_icon` wraps at 3. `set_selected_icon` / `get_selected_icon` are updated accordingly.

---

## New & Modified Files

### New files
- `weather.py`
- `activities.py`
- `collectables.py`
- `data/activities.json`

### Modified files
- `eva.py` — new state fields
- `events.py` — hygiene decay, hygiene-based happiness multiplier
- `actions.py` — gift rework, new `load_activities` delegation
- `persistence.py` — serialize/deserialize all new fields
- `display.py` — top bar (clock + weather), 5th stat bar, activity countdown screen, collectables gallery, third icon
- `main.py` — activity tick checks, inventory auto-use, milestone checks, new menu wiring
- `strings.py` / `data/strings.json` — new localization keys
- `data/gifts.json` — new functional gifts

---

## Error Handling & Edge Cases

- **Offline activity completion:** On boot, `check_activity_complete` runs before anything else. If the end time has passed, rewards are applied as if it just finished.
- **Activity during sleep window:** If a task's `active_task_end` falls inside a sleep window, it still completes — time continues counting. Eva can't *start* an activity during sleeping hours.
- **Save file migration:** All new fields use `data.get("field", default)` in `persistence.load()`. Old save files load cleanly.
- **Duplicate collectables:** `check_milestones` checks `name not in state.player_collectables` before awarding.
- **Inventory overflow:** No hard cap; functionally self-limiting since consumables are used automatically.

---

## Out of Scope

- Animated weather backgrounds (weather is text/emoji only for now)
- Eva sprite variants per weather or activity
- Activity history log
- Multiplayer or social features
