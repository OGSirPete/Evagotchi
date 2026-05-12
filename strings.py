from __future__ import annotations
import json
from pathlib import Path

_data: dict = {}

def load_strings() -> dict:
    global _data
    path = Path(__file__).parent / "data" / "strings.json"
    with open(path, encoding="utf-8") as f:
        _data = json.load(f)
    return _data

def get_strings() -> dict:
    if not _data:
        load_strings()
    return _data
