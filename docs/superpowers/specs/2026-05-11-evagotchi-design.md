# Evagotchi — Design Specification
**Date:** 2026-05-11
**Platform:** Raspberry Pi (Python, terminal-first; LCD + buttons deferred to a future update)

---

## Theme Statement
*"A little piece of Eva lives in your pocket — keep her happy, or face her mood."*

Eva is a digital companion with real emotions, real preferences, and real consequences for neglect. She cannot die, but she can shut you out until you make it right.

---

## World Rules
- Eva is always present. The device is always on. Time is real.
- Eva has genuine moods that respond to care, neglect, and attention.
- Eva cannot die or be permanently lost — but she can enter a grumpy lock-out state.
- All food, gift, and trivia content lives in JSON data files. The game engine never hardcodes content items.
- Eva grows through three life stages over real calendar days.
- Eva sleeps on a fixed real-time schedule. She cannot be fully interacted with while asleep.

---

## Tone Reference
- Original Tamagotchi (1996) — persistent need, emotional attachment, consequence for neglect
- Animal Crossing — cozy, personal, low-stakes warmth
- Real Eva's personality — populated via `traits.json` by the developer over time

---

## Forbidden
- Permadeath or game-over resets
- Currency or shop systems (no economy in v1)
- Any design decision that requires touching core engine files to add new food/gift/trivia content

---

## Core Stats

| Stat | Range | Natural Decay | Hits 0 → |
|------|-------|---------------|----------|
| **Hunger** | 0–100 | ~4 real hours (100 → 0) | Health begins draining at −1/min |
| **Happiness** | 0–100 | ~6 real hours (100 → 0) | Health begins draining at −1/min |
| **Energy** | 0–100 | ~10 real waking hours (100 → 0); recharges fully during sleep | Health begins draining at −1/min |
| **Health** | 0–100 | Only decays when Hunger = 0 OR Energy = 0 (−1/min per zero stat, stacks) | **Grumpy lock-out triggered** |

Decay is continuous and time-based. The last saved timestamp is used on load to calculate stat changes during downtime.

---

## Life Stages

| Stage | Duration | Decay Rate | Available Interactions |
|-------|----------|------------|------------------------|
| **Baby** | Days 1–3 | 50% of normal | Feed, Sleep, one mini-game (RPS) |
| **Teen** | Days 4–10 | 100% (normal) | All interactions unlocked |
| **Adult** | Day 11+ | 100% | All interactions; personality traits fully expressed |

Stage is determined by real elapsed calendar days since first boot. Stage progression is automatic and cannot be reversed.

---

## Sleep Cycle

- **Sleep window:** 10:00 PM – 8:00 AM (real local time)
- During this window: **all interactions are locked.** Energy recharges to 100 by 8:00 AM.
- If the player attempts any interaction during the sleep window, Eva stirs and Happiness drops by a small amount (−5).
- **Put to sleep** can be triggered manually before 10:00 PM to send Eva to sleep early. Once asleep, the same interaction lock applies.
- Eva wakes automatically at 8:00 AM.

---

## Player Interactions

### Feed
- Opens a list of available foods (loaded from `data/foods.json`).
- Each food has: `name`, `hunger_restore`, `happiness_modifier`, `health_modifier`, `description`.
- Eva's `traits.json` preferences can modify the effective happiness modifier for specific foods (e.g. she loves strawberries → +10 bonus).
- Available at any time during waking hours.

### Play Mini-Game
Three mini-games, all available during waking hours. Each successful round boosts Happiness (+15) and Energy (+5). Losing still provides a small Happiness boost (+5) — Eva enjoys the company regardless.

1. **Reaction Game** — A prompt appears; press the correct key within a time window. Difficulty scales with life stage.
2. **Trivia** — Multiple-choice question drawn randomly from `data/trivia.json`. Questions are about Eva (populated by the developer).
3. **Rock-Paper-Scissors** — Best of 3. Eva's choices are randomised with a slight personality bias (defined in `traits.json`).

### Put to Sleep
- Manually sends Eva to sleep before 10:00 PM.
- Triggers the sleep window state immediately.
- Available only during waking hours.

### Give Gift
- Opens a list of available gifts (loaded from `data/gifts.json`).
- Each gift has: `name`, `happiness_boost`, `description`.
- Eva's `traits.json` preferences can modify the effective happiness boost for specific gifts.
- Available at any time during waking hours.

### Apologize
- **Only available during grumpy lock-out.**
- Has a cooldown of 60 seconds between attempts (cannot be spammed).
- On success: Health is restored to 20, grumpy lock-out ends, normal interactions resume.
- Eva's apology response text is defined in `traits.json`.

---

## Grumpy Lock-out

Triggered when Health reaches 0.

- Eva ignores all interactions except **Apologize**.
- Display shows Eva in a grumpy state (text/emoji representation in terminal; sprite in future LCD update).
- Stats continue to be tracked internally but cannot be acted on until lock-out ends.
- Lock-out ends only via the Apologize interaction.
- After lock-out ends, all stats remain at their current (likely low) values — the player must immediately tend to Eva's needs.

---

## Data Files (all in `data/`)

### `foods.json`
```json
[
  {
    "name": "Strawberry",
    "hunger_restore": 20,
    "happiness_modifier": 10,
    "health_modifier": 2,
    "description": "Eva's favourite."
  }
]
```

### `gifts.json`
```json
[
  {
    "name": "Plushie",
    "happiness_boost": 25,
    "description": "A soft toy. She loves it."
  }
]
```

### `traits.json`
Defines Eva's personality preferences. Used by the engine to apply bonuses/maluses to interactions.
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

### `trivia.json`
```json
[
  {
    "question": "What is Eva's favourite colour?",
    "options": ["Red", "Blue", "Green", "Purple"],
    "correct": "Purple"
  }
]
```

---

## Architecture

```
evagotchi/
├── main.py             ← Game loop: tick, render, handle input
├── eva.py              ← Eva's state: stats, life stage, mood, save/load
├── actions.py          ← All player interactions (feed, play, sleep, gift, apologize)
├── minigames.py        ← Reaction game, Trivia, Rock-Paper-Scissors
├── events.py           ← Time-based decay engine, sleep window logic, stage progression
├── persistence.py      ← Serialise/deserialise Eva's state to a local JSON save file
├── display.py          ← Render Eva's state to terminal (stub interface for LCD later)
├── input_handler.py    ← Keyboard input (stub interface for physical buttons later)
└── data/
    ├── foods.json
    ├── gifts.json
    ├── traits.json
    └── trivia.json
```

### Module Responsibilities

| Module | Does | Does NOT |
|--------|------|----------|
| `eva.py` | Holds stat values, stage, mood state | Apply decay, handle input, file I/O |
| `events.py` | Calculates decay over elapsed time, advances life stage, enforces sleep window | Render anything |
| `actions.py` | Executes player interactions, reads data files | Decay stats passively |
| `minigames.py` | Runs mini-game logic, returns outcome | Modify Eva's stats directly (returns result to `actions.py`) |
| `persistence.py` | Read/write save file, apply offline time delta on load | Game logic |
| `display.py` | Render current state to output device | Business logic |
| `input_handler.py` | Capture input from current device | Interpret what input means (passed to `actions.py`) |

### Interface Design for Hardware Swap
`display.py` and `input_handler.py` expose a fixed interface. Swapping the terminal implementation for an LCD + button implementation requires only replacing these two files — no changes to any other module.

---

## Save / Persistence

- Eva's full state is saved to a local JSON file (`save.json`) on every interaction and on a regular tick interval.
- On load, `persistence.py` calculates the time delta since the last save and passes it to `events.py` to apply offline stat decay.
- Offline time is bounded: stats cannot go below 0 from offline decay (they bottom out and Health may reach 0, triggering lock-out on next boot).
- Save file location: `~/.evagotchi/save.json` (configurable).

---

## Hardware Target

**Now (v1):** Raspberry Pi running Python in a terminal. Keyboard input. Text/emoji display.

**Later (v2, separate update):**
- Small LCD screen (e.g. 128×64 OLED or SPI TFT)
- Physical button map (directional + confirm + cancel)
- `display.py` and `input_handler.py` are the only files that change.

---

## Out of Scope (v1)
- Currency, shop, or economy system
- Sound or audio feedback
- Network connectivity or cloud sync
- Multiple save slots
- LCD or physical button implementation
