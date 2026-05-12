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
    from display import render_message
    from input_handler import wait_for_any_key

    threshold = _REACTION_THRESHOLD[life_stage]
    delay = random.uniform(1.0, 3.0)
    render_message("Get ready...")
    time.sleep(delay)
    render_message(">>> PRESS NOW! <<<")
    start = time.time()
    wait_for_any_key()
    elapsed = time.time() - start
    won = elapsed <= threshold
    result = f"Time: {elapsed:.2f}s  ({'WIN! 🎉' if won else 'TOO SLOW 😔'})"
    render_message(result)
    return won


def play_trivia(questions: list[dict]) -> bool:
    from display import render_message, render_menu
    from input_handler import get_choice

    if not questions:
        render_message("No trivia questions available.")
        return False
    q = random.choice(questions)
    # Build menu with question as first item, options following, and Back as last
    menu_items = [q["question"]] + q["options"] + ["Back"]
    render_menu(menu_items)
    idx = get_choice(menu_items)
    # First item is the question (not selectable, but idx 0 if selected)
    # Options are indices 1..len(options)
    # Back is at len(options)+1
    if idx == 0 or idx == len(q["options"]) + 1:  # Question or Back selected
        return False
    chosen = q["options"][idx - 1]  # Adjust index for options list
    won = chosen == q["correct"]
    render_message("Correct! 🎉" if won else f"Wrong. It was: {q['correct']}")
    return won


def play_rps(rps_bias: str) -> bool:
    from display import render_message, render_menu
    from input_handler import get_choice

    render_message("Rock, Paper, Scissors — best of 3!")
    weights = [1, 1, 1]
    if rps_bias in _CHOICES:
        weights[_CHOICES.index(rps_bias)] = 3

    player_wins = 0
    eva_wins = 0

    for round_num in range(1, 4):
        if player_wins == 2 or eva_wins == 2:
            break
        render_menu(_CHOICES)
        idx = get_choice(_CHOICES)
        player_move = _CHOICES[idx]
        eva_move = random.choices(_CHOICES, weights=weights)[0]
        
        if player_move == eva_move:
            result = f"Eva chose: {eva_move}\nTie!"
        elif _WINS[player_move] == eva_move:
            result = f"Eva chose: {eva_move}\nYou win this round!"
            player_wins += 1
        else:
            result = f"Eva chose: {eva_move}\nEva wins this round!"
            eva_wins += 1
        render_message(result)

    won = player_wins > eva_wins
    final = "You won! Eva is happy. 🎉" if won else "Eva wins! She's smug. 😏"
    render_message(final)
    return won
