#!/usr/bin/env python3
"""Generate neural TTS voiceover, normalize loudness, and build sentence-grouped captions."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

from bootstrap_env import ensure_edge_tts_venv, find_binary


async def _synth_async(text: str, voice: str, rate: str, raw_mp3: Path, words_json: Path) -> None:
    import edge_tts  # imported inside the active TTS python environment

    communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with raw_mp3.open("wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_ms = chunk["offset"] / 10000.0
                dur_ms = chunk["duration"] / 10000.0
                words.append(
                    {
                        "text": chunk["text"],
                        "startMs": round(start_ms, 1),
                        "endMs": round(start_ms + dur_ms, 1),
                    }
                )
    words_json.write_text(json.dumps(words, indent=2), encoding="utf-8")


def group_captions(script_text: str, words_raw: list[dict]) -> list[dict]:
    """Shift word timings by leading silence offset and chunk cleanly inside sentences."""
    if not words_raw:
        return []
    offset = float(words_raw[0]["startMs"])
    words = []
    for w in words_raw:
        s = max(0.0, round(float(w["startMs"]) - offset, 1))
        e = max(s + 50.0, round(float(w["endMs"]) - offset, 1))
        words.append({"text": w["text"], "startMs": s, "endMs": e})

    sentences = re.split(r"(?<=[.!?])\s+", " ".join(script_text.splitlines()).strip())
    phrases: list[dict] = []
    idx = 0
    for sent in sentences:
        norm_sent = re.sub(r"[^a-z0-9]", "", sent.lower())
        if not norm_sent:
            continue
        chunk: list[dict] = []
        acc = ""
        while idx < len(words) and len(acc) < len(norm_sent):
            w = words[idx]
            chunk.append(w)
            acc += re.sub(r"[^a-z0-9]", "", w["text"].lower())
            idx += 1

        n = len(chunk)
        i = 0
        while i < n:
            rem = n - i
            if rem == 4:
                take = 2
            elif rem >= 3:
                take = 3
            else:
                take = rem
            group = chunk[i : i + take]
            i += take
            phrases.append(
                {
                    "startMs": group[0]["startMs"],
                    "endMs": group[-1]["endMs"],
                    "tokens": group,
                }
            )
    return phrases


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize human neural TTS + word-synced captions.")
    parser.add_argument("--script", type=Path, required=True, help="Plaintext script file.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for voice_raw.mp3 and voiceover.m4a.")
    parser.add_argument("--captions-out", type=Path, required=True, help="Output path for captions_phrases.json.")
    parser.add_argument("--voice", default="en-US-AvaMultilingualNeural", help="Edge-TTS voice name.")
    parser.add_argument("--rate", default="+10%", help="Edge-TTS rate adjustment (e.g. +10%%, +15%%).")
    parser.add_argument("--venv", default=str(Path.home() / ".cache/reel-studio-venv"))
    parser.add_argument("--_worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.captions_out.parent.mkdir(parents=True, exist_ok=True)
    raw_mp3 = args.out_dir / "voice_raw.mp3"
    words_raw_path = args.out_dir / "words_raw.json"
    final_m4a = args.out_dir / "voiceover.m4a"

    script_text = " ".join(
        line.strip() for line in args.script.read_text(encoding="utf-8").splitlines() if line.strip()
    )

    if not args._worker:
        tts_py = ensure_edge_tts_venv(Path(args.venv).expanduser())
        if Path(tts_py).resolve() != Path(sys.executable).resolve():
            subprocess.run(
                [
                    tts_py,
                    str(Path(__file__).resolve()),
                    "--script",
                    str(args.script),
                    "--out-dir",
                    str(args.out_dir),
                    "--captions-out",
                    str(args.captions_out),
                    "--voice",
                    args.voice,
                    "--rate",
                    args.rate,
                    "--_worker",
                ],
                check=True,
            )
            return 0

    asyncio.run(_synth_async(script_text, args.voice, args.rate, raw_mp3, words_raw_path))

    ffmpeg_bin = find_binary("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg not found; install ffmpeg to trim silence and normalize audio.")

    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(raw_mp3),
            "-af",
            "silenceremove=start_periods=1:start_duration=0.05:start_threshold=-45dB,loudnorm=I=-14:TP=-1.5:LRA=9",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(final_m4a),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    words_raw = json.loads(words_raw_path.read_text(encoding="utf-8"))
    phrases = group_captions(script_text, words_raw)
    args.captions_out.write_text(json.dumps(phrases, indent=2) + "\n", encoding="utf-8")
    print(f"Voiceover saved: {final_m4a} | Phrases: {len(phrases)} | EndMs: {phrases[-1]['endMs'] if phrases else 0}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
