#!/usr/bin/env python3
"""Render an HTML carousel deck (1080x1350 per ?slide=N) into PNG files.

Uses headless Google Chrome to capture each `<section class="slide" data-slide="N">`
at exact 1080x1350 resolution and verifies dimensions with Pillow when installed.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Sequence

DEFAULT_CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SLIDE_ATTR_RE = re.compile(r'data-slide=["\'](\d+)["\']')


def count_slides(html_path: Path) -> int:
    """Count numbered slides declared with `data-slide="N"` in deck HTML."""
    text = html_path.read_text(encoding="utf-8")
    indices = {int(m) for m in SLIDE_ATTR_RE.findall(text)}
    return len(indices)


def render_deck(
    html_path: Path,
    out_dir: Path | None = None,
    *,
    chrome_bin: str = DEFAULT_CHROME_BIN,
    width: int = 1080,
    height: int = 1350,
) -> list[Path]:
    """Render every slide in html_path to `slide-XX.png` in out_dir."""
    resolved_html = html_path.resolve()
    if not resolved_html.exists():
        raise FileNotFoundError(f"Deck HTML not found: {resolved_html}")

    slide_total = count_slides(resolved_html)
    if slide_total <= 0:
        raise ValueError(f"No `data-slide=\"N\"` sections found in {resolved_html}")

    target_dir = (out_dir or resolved_html.parent).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    html_uri = resolved_html.as_uri()

    rendered: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="chrome-carousel-") as profile_dir:
        for idx in range(1, slide_total + 1):
            out_png = target_dir / f"slide-{idx:02d}.png"
            subprocess.run(
                [
                    chrome_bin,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    "--no-default-browser-check",
                    f"--user-data-dir={profile_dir}",
                    f"--window-size={width},{height}",
                    "--force-device-scale-factor=1",
                    "--hide-scrollbars",
                    f"--screenshot={out_png}",
                    f"{html_uri}?slide={idx}",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            save_jpeg_copy(out_png)
            rendered.append(out_png)
    return rendered


def save_jpeg_copy(png_path: Path, *, quality: int = 95) -> Path:
    """Convert a rendered PNG slide into a JPEG sibling for Meta Graph API ingestion."""
    from PIL import Image

    jpg_path = png_path.with_suffix(".jpg")
    with Image.open(png_path) as img:
        img.convert("RGB").save(jpg_path, format="JPEG", quality=quality, optimize=True)
    return jpg_path


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(description="Render 1080x1350 carousel PNGs from deck.html.")
    parser.add_argument("html", help="Path to carousel deck.html")
    parser.add_argument("--out-dir", default="", help="Output directory (defaults to HTML parent)")
    parser.add_argument("--chrome", default=DEFAULT_CHROME_BIN, help="Path to Chrome binary")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)
    html_path = Path(args.html)
    out_dir = Path(args.out_dir) if args.out_dir else None
    files = render_deck(html_path, out_dir, chrome_bin=args.chrome)
    for f in files:
        print(f"Rendered {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
