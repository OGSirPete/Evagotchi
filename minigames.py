from __future__ import annotations

import random
import time

from eva import LifeStage
from strings import get_strings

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
    
    S = get_strings()
    threshold = _REACTION_THRESHOLD[life_stage]
    delay = random.uniform(1.0, 3.0)
    render_message(S["minigames"]["reaction_get_ready"])
    time.sleep(delay)
    render_message(S["minigames"]["reaction_press_now"])
    start = time.time()
    wait_for_any_key()
    elapsed = time.time() - start
    won = elapsed <= threshold
    outcome = S["minigames"]["reaction_win_outcome"] if won else S["minigames"]["reaction_lose_outcome"]
    result = S["minigames"]["reaction_result"].format(elapsed=elapsed, outcome=outcome)
    render_message(result)
    return won


def play_trivia(questions: list[dict]) -> bool:
    from display import render_message, render_menu
    from input_handler import get_choice
    
    S = get_strings()
    if not questions:
        render_message(S["minigames"]["trivia_no_questions"])
        return False
    q = random.choice(questions)
    render_message(q["question"])
    menu_items = q["options"] + [S["actions"]["back"]]
    render_menu(menu_items)
    idx = get_choice(menu_items)
    if idx == len(q["options"]):  # Back
        return False
    chosen = q["options"][idx]
    won = chosen == q["correct"]
    msg = S["minigames"]["trivia_correct"] if won else S["minigames"]["trivia_wrong"].format(correct=q["correct"])
    render_message(msg)
    return won


def play_rps(rps_bias: str) -> bool:
    from display import render_message, render_menu
    from input_handler import get_choice
    
    S = get_strings()
    render_message(S["minigames"]["rps_intro"])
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
            result = S["minigames"]["rps_tie"].format(eva_move=eva_move)
        elif _WINS[player_move] == eva_move:
            result = S["minigames"]["rps_player_wins_round"].format(eva_move=eva_move)
            player_wins += 1
        else:
            result = S["minigames"]["rps_eva_wins_round"].format(eva_move=eva_move)
            eva_wins += 1
        render_message(result)

    won = player_wins > eva_wins
    final = S["minigames"]["rps_player_wins"] if won else S["minigames"]["rps_eva_wins"]
    render_message(final)
    return won
