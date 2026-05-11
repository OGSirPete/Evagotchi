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
        idx = int(answer) - 1
        if idx < 0:
            raise IndexError
        chosen = q["options"][idx]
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
