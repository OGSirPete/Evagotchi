from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from eva import EvaState
from events import is_sleeping, get_life_stage, apply_decay
from persistence import save, load, is_save_present, DEFAULT_SAVE_PATH, SaveFileError
from actions import (
    load_foods, load_gifts, load_traits, load_trivia,
    feed, give_gift, apply_minigame_result, apologize, get_available_actions,
)
from minigames import play_reaction_game, play_trivia, play_rps
from display import render_state, render_menu, render_message, render_sleeping
from input_handler import get_choice, wait_for_any_key


def _split_elapsed(start: datetime, end: datetime) -> tuple[float, float]:
    """Split [start, end] into (sleeping_seconds, waking_seconds).
    Sleep window: hour >= 22 OR hour < 8.
    """
    sleeping = 0.0
    waking = 0.0
    current = start
    while current < end:
        next_boundary = min(
            current.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1),
            end,
        )
        seconds = (next_boundary - current).total_seconds()
        if current.hour >= 22 or current.hour < 8:
            sleeping += seconds
        else:
            waking += seconds
        current = next_boundary
    return sleeping, waking


def boot() -> EvaState:
    """Load or create Eva's state. Apply offline decay on load."""
    if is_save_present():
        try:
            state, last_saved = load()
            now = datetime.now()
            state.life_stage = get_life_stage(state.first_boot_date, now)
            sleeping_secs, waking_secs = _split_elapsed(last_saved, now)
            apply_decay(state, sleeping_secs, sleeping=True)
            apply_decay(state, waking_secs, sleeping=False)
            return state
        except SaveFileError as e:
            print(f"\n  ⚠ Save file could not be read ({e}). Starting fresh.\n")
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
