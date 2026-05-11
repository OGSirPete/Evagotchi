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
