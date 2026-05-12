"""Tests for assets.py — uses SDL dummy drivers so no display is required."""
from __future__ import annotations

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

def _make_png(path: Path) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    path.parent.mkdir(parents=True, exist_ok=True)
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    raw = b"\x00" + bytes([200, 0, 200])
    idat = chunk(b"IDAT", zlib.compress(raw))
    iend = chunk(b"IEND", b"")
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend)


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
