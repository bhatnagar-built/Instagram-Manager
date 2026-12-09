#!/usr/bin/env python3
"""Unified quality-gate runner for @bhatnagarbuilt Instagram drafts.

Wraps the installed global ig-* skill tools:
- ig-human/humanize.py & ig-human/detect.py
- ig-caption/caption.py
- ig-reel/hookscore.py & ig-reel/beats.py
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Sequence

SKILLS_ROOT = Path.home() / ".gemini" / "config" / "skills"
HUMANIZE_PY = SKILLS_ROOT / "ig-human" / "humanize.py"
DETECT_PY = SKILLS_ROOT / "ig-human" / "detect.py"
CAPTION_PY = SKILLS_ROOT / "ig-caption" / "caption.py"
HOOKSCORE_PY = SKILLS_ROOT / "ig-reel" / "hookscore.py"
BEATS_PY = SKILLS_ROOT / "ig-reel" / "beats.py"


def _run_tool(script: Path, args: Sequence[str], *, check: bool = False) -> subprocess.CompletedProcess[str]:
    """Execute one of the installed ig-* Python helper scripts."""
    if not script.exists():
        raise FileNotFoundError(f"Required skill script not found: {script}")
    return subprocess.run(
        [sys.executable, str(script), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def _humanize_in_place(file_path: Path) -> None:
    """Run humanize.py --report and overwrite file_path if --fix is requested."""
    res = _run_tool(HUMANIZE_PY, [str(file_path), "--report", "-o", str(file_path)])
    if res.stderr.strip():
        print("[humanize]", res.stderr.strip())
    if res.returncode != 0:
        print(res.stdout, file=sys.stderr)
        sys.exit(res.returncode)


def _check_human_score(file_path: Path, *, strict: bool) -> int:
    """Run detect.py in both human-readable and JSON mode; return 0 on PASS or non-strict."""
    human_res = _run_tool(DETECT_PY, [str(file_path)])
    print("=== ig-human detect ===")
    print(human_res.stdout.rstrip())
    if human_res.stderr.strip():
        print(human_res.stderr.strip(), file=sys.stderr)

    json_res = _run_tool(DETECT_PY, [str(file_path), "--json"])
    if json_res.returncode != 0:
        return json_res.returncode

    try:
        payload = json.loads(json_res.stdout)
    except json.JSONDecodeError:
        return 1 if strict else 0

    verdict = str(payload.get("verdict", "")).upper()
    if strict and verdict != "PASS":
        print(f"[FAIL] detect.py verdict is {verdict!r} (expected 'PASS').", file=sys.stderr)
        return 2
    return 0


def cmd_text(args: argparse.Namespace) -> int:
    """Lint generic text (bio, comment, reply, DM, or slide copy)."""
    path = Path(args.file)
    if args.fix:
        _humanize_in_place(path)
    return _check_human_score(path, strict=args.strict)


def cmd_caption(args: argparse.Namespace) -> int:
    """Lint an Instagram caption with caption.py and ig-human."""
    path = Path(args.file)
    if args.fix:
        _humanize_in_place(path)

    cap_args = [str(path)]
    if args.keywords:
        cap_args.extend(["--keywords", args.keywords])
    cap_res = _run_tool(CAPTION_PY, cap_args)
    print("=== ig-caption ===")
    print(cap_res.stdout.rstrip())
    if cap_res.stderr.strip():
        print(cap_res.stderr.strip(), file=sys.stderr)

    cap_json_res = _run_tool(CAPTION_PY, [*cap_args, "--json"])
    cap_failed = cap_res.returncode != 0
    if cap_json_res.returncode == 0:
        try:
            cap_data = json.loads(cap_json_res.stdout)
            if cap_data.get("errors"):
                cap_failed = True
        except json.JSONDecodeError:
            pass

    human_rc = _check_human_score(path, strict=args.strict)
    if args.strict and cap_failed:
        print("[FAIL] caption.py reported errors.", file=sys.stderr)
        return 2
    return human_rc


def cmd_reel(args: argparse.Namespace) -> int:
    """Lint a Reel script with hookscore.py, beats.py, and ig-human."""
    path = Path(args.file)
    if args.fix:
        _humanize_in_place(path)

    hook_text = args.hook
    if not hook_text:
        lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        hook_text = lines[0] if lines else ""

    rc = 0
    if hook_text:
        hook_res = _run_tool(HOOKSCORE_PY, ["--hook", hook_text])
        print("=== ig-reel hookscore ===")
        print(hook_res.stdout.rstrip())
        hook_json_res = _run_tool(HOOKSCORE_PY, ["--hook", hook_text, "--json"])
        if args.strict and hook_json_res.returncode == 0:
            try:
                hook_data = json.loads(hook_json_res.stdout)
                score = hook_data.get("total", hook_data.get("score", 0))
                if isinstance(score, (int, float)) and score < 50:
                    print(f"[FAIL] Hook score {score} is below 50.", file=sys.stderr)
                    rc = 2
            except json.JSONDecodeError:
                pass

    beats_args = [str(path)]
    if args.target:
        beats_args.extend(["--target", str(args.target)])
    beats_res = _run_tool(BEATS_PY, beats_args)
    print("\n=== ig-reel beats ===")
    print(beats_res.stdout.rstrip())

    print()
    human_rc = _check_human_score(path, strict=args.strict)
    return rc or human_rc


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(description="Run ig-* quality gates on a draft file.")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, fn, help_text in [
        ("text", cmd_text, "Run humanize/detect on bio, DM, comment, or slide copy"),
        ("caption", cmd_caption, "Run caption.py + humanize/detect on a caption"),
        ("reel", cmd_reel, "Run hookscore.py + beats.py + humanize/detect on a Reel script"),
    ]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("file", help="Path to draft text file")
        p.add_argument("--fix", action="store_true", help="Clean draft in place via humanize.py first")
        p.add_argument("--strict", action="store_true", help="Exit non-zero if checks fail")
        if name == "caption":
            p.add_argument("--keywords", default="", help="Comma-separated search keywords to check")
        if name == "reel":
            p.add_argument("--hook", default="", help="Explicit hook line (defaults to first non-empty line)")
            p.add_argument("--target", type=int, default=30, help="Target Reel duration in seconds")
        p.set_defaults(func=fn)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
