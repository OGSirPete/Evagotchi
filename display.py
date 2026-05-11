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
