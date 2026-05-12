"""One-time script: creates placeholder sprite PNGs and silent WAV files."""
from __future__ import annotations

import struct
import wave
import zlib
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"


def _png_1x1(r: int, g: int, b: int) -> bytes:
    """Return bytes of a valid 1×1 RGB PNG using stdlib only."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    raw = b"\x00" + bytes([r, g, b])
    idat = chunk(b"IDAT", zlib.compress(raw))
    iend = chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + ihdr + idat + iend


def _write_png(path: Path, r: int, g: int, b: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(_png_1x1(r, g, b))
        print(f"  created {path}")
    else:
        print(f"  exists  {path}")


def _write_wav(path: Path, duration_ms: int = 100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        num_frames = int(44100 * duration_ms / 1000)
        with wave.open(str(path), "w") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(44100)
            f.writeframes(struct.pack("<" + "h" * num_frames, *([0] * num_frames)))
        print(f"  created {path}")
    else:
        print(f"  exists  {path}")


EVA_SPRITES = [
    ("baby_idle_0",   180, 100, 200),
    ("baby_idle_1",   170,  90, 190),
    ("baby_idle_2",   160,  80, 180),
    ("baby_happy_0",  255, 200, 100),
    ("baby_happy_1",  255, 220, 120),
    ("teen_idle_0",   100, 180, 200),
    ("teen_idle_1",    90, 170, 190),
    ("teen_idle_2",    80, 160, 180),
    ("teen_happy_0",  200, 255, 150),
    ("teen_happy_1",  210, 255, 160),
    ("adult_idle_0",  200, 100, 180),
    ("adult_idle_1",  190,  90, 170),
    ("adult_idle_2",  180,  80, 160),
    ("adult_happy_0", 255, 150, 200),
    ("adult_happy_1", 255, 160, 210),
    ("grumpy_0",      200,  50,  50),
    ("grumpy_1",      180,  40,  40),
    ("sleeping_0",     80,  80, 160),
    ("sleeping_1",     70,  70, 150),
]

UI_SPRITES = [
    ("icon_stats",    100, 200, 255),
    ("icon_menu",     100, 255, 150),
    ("icon_selected", 255, 255, 100),
    ("bar_fill",       80, 200,  80),
    ("bar_empty",      50,  50,  50),
    ("background",     15,  15,  35),
    ("overlay_bg",      0,   0,   0),
]

SFX   = ["button_nav", "button_select", "feed", "gift", "grumpy", "apology"]
MUSIC = ["win_jingle"]


def main() -> None:
    print("Eva sprites…")
    for name, r, g, b in EVA_SPRITES:
        _write_png(ASSETS / "textures" / "eva" / f"{name}.png", r, g, b)

    print("UI sprites…")
    for name, r, g, b in UI_SPRITES:
        _write_png(ASSETS / "textures" / "ui" / f"{name}.png", r, g, b)

    print("SFX…")
    for name in SFX:
        _write_wav(ASSETS / "sounds" / "sfx" / f"{name}.wav")

    print("Music…")
    for name in MUSIC:
        _write_wav(ASSETS / "sounds" / "music" / f"{name}.wav", duration_ms=500)

    print("\nDone. Replace these files with your real artwork and sounds.")


if __name__ == "__main__":
    main()
