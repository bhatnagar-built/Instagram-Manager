#!/usr/bin/env python3
"""Upload and publish a local MP4 Reel directly via Meta Instagram Graph API resumable upload."""

from __future__ import annotations

import argparse
import json
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from bootstrap_env import find_binary


def load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def has_moov_before_mdat(video_path: Path) -> bool:
    atoms: list[str] = []
    with video_path.open("rb") as f:
        pos = 0
        f.seek(0, 2)
        end = f.tell()
        f.seek(0)
        while pos < end:
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            sz, typ = struct.unpack(">I4s", hdr)
            atoms.append(typ.decode("latin1", "replace"))
            if sz == 1:
                sz = struct.unpack(">Q", f.read(8))[0]
            elif sz == 0:
                break
            pos += sz
            f.seek(pos)
    return "moov" in atoms and "mdat" in atoms and atoms.index("moov") < atoms.index("mdat")


def ensure_faststart(video_path: Path, tmp_dir: Path) -> Path:
    if has_moov_before_mdat(video_path):
        return video_path
    out_path = tmp_dir / f"faststart_{video_path.name}"
    ffmpeg_bin = find_binary("ffmpeg")
    if ffmpeg_bin:
        subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(video_path), "-c", "copy", "-movflags", "+faststart", str(out_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return out_path
    avconvert_bin = find_binary("avconvert")
    if avconvert_bin:
        subprocess.run(
            [avconvert_bin, "--preset", "PresetPassthrough", "--source", str(video_path), "--output", str(out_path), "--replace"],
            check=True,
        )
        return out_path
    raise RuntimeError("MP4 has moov after mdat and neither ffmpeg nor avconvert is installed to faststart it.")


def http_json(method: str, url: str, params: dict[str, str] | None = None, timeout: int = 60) -> dict:
    data = None
    if method == "GET" and params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    elif method == "POST" and params:
        data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} on {method} {url.split('?')[0]}: {body}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish a local MP4 Reel via Instagram Graph API resumable upload.")
    parser.add_argument("--video", type=Path, required=True, help="Local MP4 file path.")
    parser.add_argument("--caption", type=Path, required=True, help="Caption text file.")
    parser.add_argument("--env", type=Path, default=Path(".env"), help="Path to .env with IG_USER_ID and IG_ACCESS_TOKEN.")
    parser.add_argument("--dry-run", action="store_true", help="Validate auth, caption, and faststart MP4 without publishing.")
    args = parser.parse_args()

    env = load_env(args.env)
    user_id = env["IG_USER_ID"]
    token = env["IG_ACCESS_TOKEN"]
    api_base = env.get("IG_API_BASE", "https://graph.facebook.com/v21.0").rstrip("/")
    caption = args.caption.read_text(encoding="utf-8").strip()

    with tempfile.TemporaryDirectory() as td:
        ready_video = ensure_faststart(args.video.resolve(), Path(td))
        video_bytes = ready_video.read_bytes()
        file_size = len(video_bytes)

        if args.dry_run:
            me = http_json("GET", f"{api_base}/{user_id}", {"fields": "id,username", "access_token": token})
            print(f"[DRY RUN] Auth OK: {me} | Video bytes: {file_size} | Faststart OK | Caption chars: {len(caption)}")
            return 0

        container = http_json(
            "POST",
            f"{api_base}/{user_id}/media",
            {
                "media_type": "REELS",
                "upload_type": "resumable",
                "caption": caption,
                "share_to_feed": "true",
                "access_token": token,
            },
        )
        container_id = str(container["id"])
        upload_uri = container["uri"]
        print(f"Created resumable container {container_id}; uploading {file_size} bytes...")

        up_req = urllib.request.Request(
            upload_uri,
            data=video_bytes,
            method="POST",
            headers={
                "Authorization": f"OAuth {token}",
                "offset": "0",
                "file_size": str(file_size),
                "Content-Type": "application/octet-stream",
            },
        )
        with urllib.request.urlopen(up_req, timeout=240) as resp:
            up_res = json.loads(resp.read().decode("utf-8"))
        print("Upload response:", json.dumps(up_res))

        deadline = time.monotonic() + 240
        while True:
            status_res = http_json(
                "GET",
                f"{api_base}/{container_id}",
                {"fields": "status_code,status", "access_token": token},
            )
            print("Container status:", json.dumps(status_res))
            code = str(status_res.get("status_code", "")).upper()
            if code == "FINISHED":
                break
            if code in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Container failed: {status_res}")
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Timed out waiting for container {container_id}")
            time.sleep(5)

        pub_res = http_json(
            "POST",
            f"{api_base}/{user_id}/media_publish",
            {"creation_id": container_id, "access_token": token},
        )
        media_id = str(pub_res["id"])
        details = http_json(
            "GET",
            f"{api_base}/{media_id}",
            {"fields": "id,permalink,media_type,timestamp", "access_token": token},
        )
        print("Published media details:", json.dumps(details, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
