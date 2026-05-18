from __future__ import annotations

import json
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
from weather import get_or_refresh_weather
from activities import (
    get_available_activities, start_activity,
    check_activity_complete, cancel_activity, get_task_remaining_seconds,
)
from collectables import apply_inventory, update_care_streak, award_activity_badge, check_milestones
from display import (
    init as display_init,
    render_state, render_stats_overlay, render_sleeping,
    render_menu, render_message, render_activity_busy,
    render_collectables_gallery, clear_screen,
)
from input_handler import init as input_init, get_icon_action, get_choice, wait_for_any_key, poll_button
from assets import load_all, play_sfx, play_music
from strings import get_strings


def _load_config() -> dict:
    path = Path(__file__).parent / "config.json"
    with open(path) as f:
        return json.load(f)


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


def _run_minigame(state: EvaState, traits: dict, trivia_questions: list[dict], assets) -> None:
    S = get_strings()
    options = [S["minigames"]["menu_reaction"], S["minigames"]["menu_trivia"], S["minigames"]["menu_rps"], S["actions"]["back"]]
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
    if won:
        play_music(assets, "win_jingle")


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
    fps              = config["screen"]["fps"]
    frame_ms         = max(1, 1000 // fps)
    manually_awake   = False

    while True:
        now     = datetime.now()
        elapsed = (now - last_tick).total_seconds()
        last_tick = now

        state.life_stage = get_life_stage(state.first_boot_date, now)
        get_or_refresh_weather(state, now)

        # reset manual wake once the natural wake time arrives
        if not is_sleeping(now):
            manually_awake = False

        # ── sleeping ──────────────────────────────────────────────────────────
        if is_sleeping(now) and not manually_awake:
            apply_decay(state, elapsed, sleeping=True)
            save(state)
            render_sleeping()
            btn = None
            while btn is None:
                render_sleeping()
                btn = poll_button(frame_ms)
            if btn == "select":
                manually_awake = True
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
                new_collectables = check_milestones(state)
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
            new_collectables = check_milestones(state)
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
            # Inner loop: re-renders every second so the clock ticks live.
            # Exits when the activity deadline is reached OR the user presses a button.
            user_interrupted = False
            while True:
                now = datetime.now()
                if state.active_task_end and now >= datetime.fromisoformat(state.active_task_end):
                    break  # activity done — let outer loop apply rewards via check_activity_complete
                remaining = get_task_remaining_seconds(state, now)
                render_activity_busy(state, now, remaining)
                if poll_button(1000) is not None:
                    user_interrupted = True
                    break

            if not user_interrupted:
                continue  # activity finished — restart outer loop to handle rewards + messages

            # Button pressed: skip icon nav and go straight to action menu so user can cancel
            actions = get_available_actions(state, now)
            render_menu(actions)
            choice = get_choice(actions)
            action = actions[choice]
            if action == S["actions"]["cancel_activity"]:
                cancel_activity(state)
                render_message(S["responses"]["activity_cancel"])
            wait_for_any_key()
            save(state)
            continue

        else:
            pass  # rendering is handled inside get_icon_action via on_idle

        # ── icon navigation ───────────────────────────────────────────────────
        icon = get_icon_action(on_idle=lambda: render_state(state, datetime.now()))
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


if __name__ == "__main__":
    main()
