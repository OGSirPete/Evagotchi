"""Tests for assets.py — uses SDL dummy drivers so no display is required."""
from __future__ import annotations

import json
import os
import struct
import wave
import zlib
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

pygame.init()  # initialise once for the whole module


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_png(path: Path, width: int = 1, height: int = 1) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    # One filter byte per row, then RGB per pixel
    raw = b"".join(b"\x00" + bytes([200, 0, 200]) * width for _ in range(height))
    idat = chunk(b"IDAT", zlib.compress(raw))
    iend = chunk(b"IEND", b"")
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend)


def _make_spritesheet(sheet_dir: Path, name: str, sprite_w: int = 4, sprite_h: int = 4) -> None:
    """Create a minimal PNG sprite sheet + matching JSON descriptor."""
    # Sheet with 2 directions × 2 animations × 2 frames = 8 total sprites (horizontal)
    cols = 8
    sheet_w = sprite_w * cols
    sheet_h = sprite_h * 2  # 2 rows (down, left)
    _make_png(sheet_dir / f"{name}.png", width=sheet_w, height=sheet_h)

    frames = []
    directions = ["down", "left"]
    animations = [("idle", 2), ("walk", 2)]  # (anim_name, frame_count) — 4 cols per row = 8 total
    for row_idx, direction in enumerate(directions):
        col = 0
        for anim_name, count in animations:
            for anim_frame in range(count):
                frames.append({
                    "id": f"{direction}-{anim_name}-{anim_frame}",
                    "direction": direction,
                    "animation": anim_name,
                    "anim_frame": anim_frame,
                    "x": col * sprite_w,
                    "y": row_idx * sprite_h,
                    "coord_x": col,
                    "coord_y": row_idx,
                    "w": sprite_w,
                    "h": sprite_h,
                })
                col += 1

    meta = {"frames": frames, "size": {"w": sheet_w, "h": sheet_h, "sprite_w": sprite_w, "sprite_h": sprite_h}}
    (sheet_dir / f"{name}.json").write_text(json.dumps(meta), encoding="utf-8")


def _make_wav(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(44100)
        f.writeframes(struct.pack("<100h", *([0] * 100)))


# ── get_frames ────────────────────────────────────────────────────────────────

def test_get_frames_unknown_state_returns_one_fallback_surface():
    from assets import Assets, get_frames
    a = Assets()
    frames = get_frames(a, "nonexistent_state")
    assert len(frames) == 1
    assert isinstance(frames[0], pygame.Surface)


def test_get_frames_known_state_returns_loaded_frames():
    from assets import Assets, get_frames
    a = Assets(textures={"teen_idle": [pygame.Surface((32, 32))]})
    frames = get_frames(a, "teen_idle")
    assert len(frames) == 1


# ── frame auto-detection ──────────────────────────────────────────────────────

def test_load_all_detects_two_frames(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    eva_dir = tmp_path / "textures" / "eva"
    _make_png(eva_dir / "teen_idle_0.png")
    _make_png(eva_dir / "teen_idle_1.png")

    from assets import load_all
    a = load_all({})
    assert len(a.textures["teen_idle"]) == 2


def test_load_all_stops_scanning_at_gap(tmp_path, monkeypatch):
    """Frame scanning must stop at the first missing index, not skip gaps."""
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    eva_dir = tmp_path / "textures" / "eva"
    _make_png(eva_dir / "grumpy_0.png")
    # grumpy_1.png intentionally absent

    from assets import load_all
    a = load_all({})
    assert len(a.textures["grumpy"]) == 1


def test_load_all_missing_sprite_dir_falls_back(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")
    # No assets directory at all

    from assets import load_all
    a = load_all({})
    assert len(a.textures["baby_idle"]) == 1
    assert isinstance(a.textures["baby_idle"][0], pygame.Surface)


# ── sound fallbacks ───────────────────────────────────────────────────────────

def test_play_sfx_missing_sound_does_not_raise():
    from assets import Assets, play_sfx
    play_sfx(Assets(), "nonexistent")  # must not raise


def test_play_music_missing_track_does_not_raise():
    from assets import Assets, play_music
    play_music(Assets(), "win_jingle")  # must not raise


def test_load_all_loads_wav_when_present(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    _make_wav(tmp_path / "sounds" / "sfx" / "feed.wav")

    from assets import load_all
    a = load_all({})
    assert "feed" in a.sounds


def test_load_all_missing_wav_absent_from_sounds(tmp_path, monkeypatch):
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    from assets import load_all
    a = load_all({})
    assert "feed" not in a.sounds


# ── sprite sheet loading ──────────────────────────────────────────────────────

def test_spritesheet_idle_loads_correct_frame_count(tmp_path, monkeypatch):
    """Sprite sheet idle clip should yield exactly as many frames as in the JSON."""
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    sheet_dir = tmp_path / "textures" / "TestTexturas"
    sheet_dir.mkdir(parents=True)
    _make_spritesheet(sheet_dir, "Eva Test", sprite_w=4, sprite_h=4)
    # _make_spritesheet creates 2 idle + 2 walk frames per direction

    from assets import load_all
    a = load_all({})
    assert len(a.textures["baby_idle"]) == 2, "idle clip should have 2 frames"
    assert len(a.textures["teen_idle"]) == 2
    assert len(a.textures["adult_idle"]) == 2


def test_spritesheet_happy_loads_walk_clip(tmp_path, monkeypatch):
    """Happy state should be mapped to the 'walk' animation clip."""
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    sheet_dir = tmp_path / "textures" / "TestTexturas"
    sheet_dir.mkdir(parents=True)
    _make_spritesheet(sheet_dir, "Eva Test", sprite_w=4, sprite_h=4)

    from assets import load_all
    a = load_all({})
    assert len(a.textures["baby_happy"]) == 2, "happy (walk) clip should have 2 frames"
    assert all(isinstance(f, pygame.Surface) for f in a.textures["baby_happy"])


def test_spritesheet_frames_are_correct_size(tmp_path, monkeypatch):
    """Each extracted frame surface must match sprite_w × sprite_h from the sheet."""
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    sheet_dir = tmp_path / "textures" / "TestTexturas"
    sheet_dir.mkdir(parents=True)
    _make_spritesheet(sheet_dir, "Eva Test", sprite_w=8, sprite_h=6)

    from assets import load_all
    a = load_all({})
    for frame in a.textures["teen_idle"]:
        assert frame.get_size() == (8, 6), f"expected (8, 6), got {frame.get_size()}"


def test_spritesheet_missing_json_falls_back_to_individual_files(tmp_path, monkeypatch):
    """If the JSON is absent, loading must silently fall back to individual PNGs."""
    import assets as _assets_mod
    monkeypatch.setattr(_assets_mod, "TEXTURES_DIR", tmp_path / "textures")
    monkeypatch.setattr(_assets_mod, "SOUNDS_DIR",   tmp_path / "sounds")

    # PNG present but JSON absent — should trigger fallback
    sheet_dir = tmp_path / "textures" / "TestTexturas"
    sheet_dir.mkdir(parents=True)
    _make_png(sheet_dir / "Eva Test.png", width=4, height=4)
    # no Eva Test.json

    eva_dir = tmp_path / "textures" / "eva"
    _make_png(eva_dir / "baby_idle_0.png")
    _make_png(eva_dir / "baby_idle_1.png")

    from assets import load_all
    a = load_all({})
    assert len(a.textures["baby_idle"]) == 2, "should fall back to 2 individual PNG frames"


def test_real_eva_spritesheet_loads(monkeypatch):
    """Integration test: the real Eva Test sheet must load 4 idle and 6 walk frames."""
    import assets as _assets_mod
    # Use the real assets directory — no monkeypatching

    from assets import load_all
    a = load_all({})
    assert len(a.textures["baby_idle"])  == 4, f"expected 4 idle frames, got {len(a.textures['baby_idle'])}"
    assert len(a.textures["baby_happy"]) == 6, f"expected 6 walk frames, got {len(a.textures['baby_happy'])}"
    assert len(a.textures["teen_idle"])  == 4
    assert len(a.textures["adult_idle"]) == 4
    assert all(isinstance(f, pygame.Surface) for f in a.textures["adult_idle"])
