#!/usr/bin/env python3
"""Synthesize clean physical sound effects (whoosh, shutter, lock, impact) with Python stdlib."""

from __future__ import annotations

import argparse
import math
import random
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100


def write_wav(path: Path, samples: list[float]) -> None:
    peak = max((abs(s) for s in samples), default=1.0) or 1.0
    scale = 0.85 / peak
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        buf = bytearray()
        for s in samples:
            val = max(-32767, min(32767, int(s * scale * 32767)))
            buf += struct.pack("<h", val)
        wf.writeframes(bytes(buf))


def generate_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)

    # 1. Soft air whoosh (0.38s)
    n = int(0.38 * SAMPLE_RATE)
    lp = 0.0
    whoosh: list[float] = []
    for i in range(n):
        t = i / n
        env = math.sin(math.pi * t) ** 1.6
        alpha = 0.04 + 0.22 * math.sin(math.pi * t)
        lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
        whoosh.append(lp * env)
    write_wav(out_dir / "whoosh.wav", whoosh)

    # 2. Mechanical camera shutter click (0.14s)
    n = int(0.14 * SAMPLE_RATE)
    shutter: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        burst1 = math.exp(-t * 140.0)
        burst2 = math.exp(-max(0.0, t - 0.048) * 160.0) if t >= 0.048 else 0.0
        tone = math.sin(2 * math.pi * 1850 * t) * 0.25 + math.sin(2 * math.pi * 620 * t) * 0.35
        shutter.append((burst1 + 0.8 * burst2) * (rng.uniform(-0.7, 0.7) + tone))
    write_wav(out_dir / "shutter.wav", shutter)

    # 3. Mechanical reticle lock snap (0.12s)
    n = int(0.12 * SAMPLE_RATE)
    lock: list[float] = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 95.0)
        sig = (
            math.sin(2 * math.pi * 980 * t) * 0.5
            + math.sin(2 * math.pi * 1470 * t) * 0.3
            + rng.uniform(-0.3, 0.3)
        ) * env
        lock.append(sig)
    write_wav(out_dir / "lock.wav", lock)

    # 4. Warm sub-bass transition impact (0.55s)
    n = int(0.55 * SAMPLE_RATE)
    impact: list[float] = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 42.0 + 68.0 * math.exp(-t * 18.0)
        phase += 2 * math.pi * freq / SAMPLE_RATE
        env = math.exp(-t * 6.5) * (1.0 - math.exp(-t * 250.0))
        transient = rng.uniform(-0.4, 0.4) * math.exp(-t * 80.0)
        impact.append(math.sin(phase) * env + transient)
    write_wav(out_dir / "impact.wav", impact)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate local physical SFX WAV files.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for WAV files.")
    args = parser.parse_args()
    generate_all(args.out_dir.resolve())
    print(f"Generated whoosh.wav, shutter.wav, lock.wav, impact.wav in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
