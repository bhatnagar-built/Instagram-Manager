#!/usr/bin/env python3
"""Official Meta Instagram Graph API auto-publish pipeline for @bhatnagarbuilt.

Manages the local approval queue in queue/posts.json and publishes approved or
due scheduled posts via the official Instagram Graph API. Never stores Instagram
passwords and never automates browser logins.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_QUEUE_PATH = ROOT_DIR / "queue" / "posts.json"
DEFAULT_LOG_PATH = ROOT_DIR / "brand" / "log.md"
DEFAULT_ENV_PATH = ROOT_DIR / ".env"
DEFAULT_API_BASE = "https://graph.instagram.com/v21.0"
VALID_MEDIA_TYPES = ("IMAGE", "CAROUSEL", "REELS", "STORIES")


def load_dotenv(env_path: Path = DEFAULT_ENV_PATH) -> None:
    """Populate os.environ from a .env file without overriding existing vars."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def parse_iso_timestamp(value: str) -> datetime:
    """Parse an ISO-8601 string into a UTC-aware datetime."""
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt.astimezone(timezone.utc)


def is_due(post: dict[str, Any], now_utc: datetime) -> bool:
    """Return True if a post is eligible to publish at now_utc."""
    status = post.get("status")
    if status == "approved":
        return True
    if status == "scheduled":
        scheduled_at = post.get("scheduled_at")
        if not scheduled_at:
            return True
        return parse_iso_timestamp(scheduled_at) <= now_utc
    return False


def validate_post(post: dict[str, Any]) -> list[str]:
    """Validate required fields and public HTTPS media URLs for a queued post."""
    errors: list[str] = []
    media_type = str(post.get("media_type", "")).upper()
    if media_type not in VALID_MEDIA_TYPES:
        errors.append(f"Unsupported media_type {media_type!r}; expected one of {VALID_MEDIA_TYPES}.")

    urls = post.get("media_urls") or []
    if not isinstance(urls, list) or not urls:
        errors.append("media_urls must be a non-empty list of public HTTPS URLs.")
    else:
        for idx, url in enumerate(urls):
            if not isinstance(url, str) or not url.startswith("https://"):
                errors.append(f"media_urls[{idx}] must start with 'https://' (got {url!r}).")

    if media_type == "CAROUSEL" and (len(urls) < 2 or len(urls) > 10):
        errors.append(f"CAROUSEL requires 2 to 10 media URLs (got {len(urls)}).")
    if media_type in ("IMAGE", "REELS", "STORIES") and len(urls) != 1:
        errors.append(f"{media_type} requires exactly 1 media URL (got {len(urls)}).")

    cover_url = post.get("cover_url")
    if cover_url and not str(cover_url).startswith("https://"):
        errors.append(f"cover_url must start with 'https://' (got {cover_url!r}).")
    return errors


def load_queue(queue_path: Path = DEFAULT_QUEUE_PATH) -> dict[str, Any]:
    """Load queue/posts.json."""
    if not queue_path.exists():
        return {"version": 1, "posts": []}
    return json.loads(queue_path.read_text(encoding="utf-8"))


def save_queue(data: dict[str, Any], queue_path: Path = DEFAULT_QUEUE_PATH) -> None:
    """Persist queue/posts.json atomically."""
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = queue_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(queue_path)


def append_publish_log(post: dict[str, Any], media_id: str, log_path: Path = DEFAULT_LOG_PATH) -> None:
    """Append a published post row to brand/log.md."""
    if not log_path.exists():
        return
    date_str = datetime.now().strftime("%Y-%m-%d")
    topic = (post.get("hook") or post.get("caption") or "").replace("\n", " ").strip()[:60]
    topic = topic.replace("|", "/")
    pillar = (post.get("pillar") or "-").replace("|", "/")
    row = f"| {date_str} | `{post['id']}` | {post['media_type']} | {pillar} | {topic} | published | `{media_id}` | Auto-published via Graph API |\n"
    existing = log_path.read_text(encoding="utf-8")
    placeholder = "| _(no posts published via pipeline yet)_ | - | - | - | - | - | - | - |\n"
    if placeholder in existing:
        existing = existing.replace(placeholder, "")
    log_path.write_text(existing + row, encoding="utf-8")


class GraphApiError(RuntimeError):
    """Raised when the Meta Instagram Graph API returns an error."""


class GraphApiClient:
    """Minimal stdlib HTTP client for the official Instagram Graph API."""

    def __init__(self, user_id: str, access_token: str, api_base: str = DEFAULT_API_BASE) -> None:
        self.user_id = user_id
        self.access_token = access_token
        self.api_base = api_base.rstrip("/")

    def request(self, method: str, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute a GET or POST request against the Graph API."""
        query_params = dict(params or {})
        query_params["access_token"] = self.access_token
        url = f"{self.api_base}/{path.lstrip('/')}"

        data: bytes | None = None
        if method.upper() == "GET":
            url = f"{url}?{urllib.parse.urlencode(query_params)}"
        elif method.upper() == "POST":
            data = urllib.parse.urlencode(query_params).encode("utf-8")
        else:
            raise ValueError(f"Unsupported HTTP method: {method}")

        req = urllib.request.Request(url, data=data, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise GraphApiError(f"HTTP {exc.code} on {method} {path}: {body}") from exc
        except urllib.error.URLError as exc:
            raise GraphApiError(f"Network error on {method} {path}: {exc.reason}") from exc

    def check_auth(self) -> dict[str, Any]:
        """Verify IG_USER_ID and IG_ACCESS_TOKEN."""
        fields = "id,username,account_type" if "graph.instagram.com" in self.api_base else "id,username,name"
        return self.request("GET", f"{self.user_id}", {"fields": fields})

    def create_container(self, payload: dict[str, Any]) -> str:
        """Create a media container and return its creation_id."""
        res = self.request("POST", f"{self.user_id}/media", payload)
        creation_id = res.get("id")
        if not creation_id:
            raise GraphApiError(f"Missing container id in response: {res}")
        return str(creation_id)

    def wait_for_container(self, creation_id: str, *, timeout_sec: int = 180, poll_sec: int = 5) -> None:
        """Poll container status until FINISHED."""
        deadline = time.monotonic() + timeout_sec
        while True:
            res = self.request("GET", creation_id, {"fields": "status_code,status"})
            status_code = str(res.get("status_code", "FINISHED")).upper()
            if status_code == "FINISHED":
                return
            if status_code in ("ERROR", "EXPIRED"):
                raise GraphApiError(f"Container {creation_id} failed with {status_code}: {res}")
            if time.monotonic() >= deadline:
                raise GraphApiError(f"Timed out waiting for container {creation_id} (last status: {res})")
            time.sleep(poll_sec)

    def publish_container(self, creation_id: str) -> str:
        """Publish a finished container and return the published Instagram media ID."""
        res = self.request("POST", f"{self.user_id}/media_publish", {"creation_id": creation_id})
        media_id = res.get("id")
        if not media_id:
            raise GraphApiError(f"Missing published media id in response: {res}")
        return str(media_id)


def _is_video_url(url: str) -> bool:
    """Detect whether a media URL points to a video asset by extension."""
    path = urllib.parse.urlparse(url).path.lower()
    return path.endswith((".mp4", ".mov", ".m4v"))


def build_container_plan(post: dict[str, Any]) -> dict[str, Any]:
    """Build the Graph API container payload(s) for IMAGE, CAROUSEL, REELS, or STORIES."""
    media_type = post["media_type"].upper()
    urls: list[str] = post["media_urls"]
    caption = post.get("caption") or ""
    alt_text = post.get("alt_text") or ""

    if media_type == "IMAGE":
        payload: dict[str, Any] = {"image_url": urls[0], "caption": caption}
        if alt_text:
            payload["alt_text"] = alt_text
        return {"mode": "SINGLE", "payload": payload}

    if media_type == "REELS":
        payload = {"media_type": "REELS", "video_url": urls[0], "caption": caption, "share_to_feed": "true"}
        if post.get("cover_url"):
            payload["cover_url"] = post["cover_url"]
        return {"mode": "SINGLE", "payload": payload}

    if media_type == "STORIES":
        key = "video_url" if _is_video_url(urls[0]) else "image_url"
        return {"mode": "SINGLE", "payload": {"media_type": "STORIES", key: urls[0]}}

    children = []
    for url in urls:
        if _is_video_url(url):
            children.append({"is_carousel_item": "true", "media_type": "VIDEO", "video_url": url})
        else:
            children.append({"is_carousel_item": "true", "image_url": url})
    return {
        "mode": "CAROUSEL",
        "children": children,
        "parent": {"media_type": "CAROUSEL", "caption": caption},
    }


def publish_post(client: GraphApiClient, post: dict[str, Any]) -> str:
    """Execute the full container -> wait -> publish flow for one post."""
    plan = build_container_plan(post)
    if plan["mode"] == "SINGLE":
        creation_id = client.create_container(plan["payload"])
        client.wait_for_container(creation_id)
        return client.publish_container(creation_id)

    child_ids: list[str] = []
    for child_payload in plan["children"]:
        child_id = client.create_container(child_payload)
        client.wait_for_container(child_id)
        child_ids.append(child_id)

    parent_payload = dict(plan["parent"])
    parent_payload["children"] = ",".join(child_ids)
    parent_id = client.create_container(parent_payload)
    client.wait_for_container(parent_id)
    return client.publish_container(parent_id)


def _client_from_env() -> GraphApiClient:
    """Create a GraphApiClient from environment variables."""
    user_id = os.environ.get("IG_USER_ID", "").strip()
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    api_base = os.environ.get("IG_API_BASE", DEFAULT_API_BASE).strip() or DEFAULT_API_BASE
    if not user_id or not token:
        raise GraphApiError("Missing IG_USER_ID or IG_ACCESS_TOKEN. Copy .env.example to .env and fill credentials.")
    return GraphApiClient(user_id=user_id, access_token=token, api_base=api_base)


def cmd_list(args: argparse.Namespace) -> int:
    """Print queued posts."""
    queue = load_queue(Path(args.queue))
    posts = queue.get("posts", [])
    if not posts:
        print("Queue is empty (queue/posts.json).")
        return 0
    for p in posts:
        sched = p.get("scheduled_at") or "-"
        preview = (p.get("caption") or "").replace("\n", " ")[:48]
        print(f"{p['id']:20}  {p['media_type']:8}  {p['status']:10}  {sched:25}  {preview}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    """Add a new draft post to queue/posts.json."""
    queue_path = Path(args.queue)
    queue = load_queue(queue_path)
    posts: list[dict[str, Any]] = queue.setdefault("posts", [])
    if any(p["id"] == args.id for p in posts):
        print(f"Post id {args.id!r} already exists in queue.", file=sys.stderr)
        return 1

    caption = args.caption
    if args.caption_file:
        caption = Path(args.caption_file).read_text(encoding="utf-8").strip()

    post: dict[str, Any] = {
        "id": args.id,
        "media_type": args.type.upper(),
        "status": "draft",
        "media_urls": args.media,
        "caption": caption,
        "alt_text": args.alt_text or "",
        "cover_url": args.cover_url or "",
        "pillar": args.pillar or "",
        "hook": args.hook or "",
        "scheduled_at": args.scheduled_at or "",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "published_media_id": None,
        "published_at": None,
        "last_error": None,
    }
    errors = validate_post(post)
    if errors:
        for err in errors:
            print(f"[validation error] {err}", file=sys.stderr)
        return 2

    posts.append(post)
    save_queue(queue, queue_path)
    print(f"Added draft post {args.id!r} ({post['media_type']}) to {queue_path}.")
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    """Mark a draft post as approved or scheduled."""
    queue_path = Path(args.queue)
    queue = load_queue(queue_path)
    for post in queue.get("posts", []):
        if post["id"] == args.id:
            if post.get("status") == "published":
                print(f"Post {args.id!r} is already published.", file=sys.stderr)
                return 1
            errors = validate_post(post)
            if errors:
                for err in errors:
                    print(f"[validation error] {err}", file=sys.stderr)
                return 2
            if args.at:
                parse_iso_timestamp(args.at)
                post["scheduled_at"] = args.at
                post["status"] = "scheduled"
            else:
                post["status"] = "approved"
            post["last_error"] = None
            save_queue(queue, queue_path)
            print(f"Post {args.id!r} -> status={post['status']} scheduled_at={post.get('scheduled_at') or 'immediate'}")
            return 0
    print(f"Post {args.id!r} not found.", file=sys.stderr)
    return 1


def cmd_cancel(args: argparse.Namespace) -> int:
    """Revert a non-published post back to draft."""
    queue_path = Path(args.queue)
    queue = load_queue(queue_path)
    for post in queue.get("posts", []):
        if post["id"] == args.id:
            if post.get("status") == "published":
                print(f"Post {args.id!r} is already published.", file=sys.stderr)
                return 1
            post["status"] = "draft"
            save_queue(queue, queue_path)
            print(f"Post {args.id!r} reverted to draft.")
            return 0
    print(f"Post {args.id!r} not found.", file=sys.stderr)
    return 1


def cmd_check_auth(_: argparse.Namespace) -> int:
    """Verify Meta Graph API credentials."""
    try:
        client = _client_from_env()
        info = client.check_auth()
    except GraphApiError as exc:
        print(f"[auth failed] {exc}", file=sys.stderr)
        return 1
    print("Authenticated:", json.dumps(info, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Publish all due approved/scheduled posts (or dry-run)."""
    queue_path = Path(args.queue)
    log_path = Path(args.log)
    queue = load_queue(queue_path)
    now_utc = datetime.now(timezone.utc)

    candidates = [
        p for p in queue.get("posts", [])
        if (args.id and p["id"] == args.id and p.get("status") in ("approved", "scheduled"))
        or (not args.id and is_due(p, now_utc))
    ]

    if not candidates:
        print("No approved or due scheduled posts to publish.")
        return 0

    client: GraphApiClient | None = None
    if not args.dry_run:
        try:
            client = _client_from_env()
        except GraphApiError as exc:
            print(f"[auth error] {exc}", file=sys.stderr)
            return 1

    had_failure = False
    for post in candidates:
        errors = validate_post(post)
        if errors:
            had_failure = True
            msg = "; ".join(errors)
            print(f"[skip {post['id']}] {msg}", file=sys.stderr)
            if not args.dry_run:
                post["status"] = "failed"
                post["last_error"] = msg
            continue

        if args.dry_run:
            plan = build_container_plan(post)
            print(f"[dry-run] Would publish {post['id']} ({post['media_type']}):")
            print(json.dumps(plan, indent=2))
            continue

        assert client is not None
        try:
            media_id = publish_post(client, post)
            post["status"] = "published"
            post["published_media_id"] = media_id
            post["published_at"] = datetime.now(timezone.utc).isoformat()
            post["last_error"] = None
            append_publish_log(post, media_id, log_path)
            print(f"[published] {post['id']} -> media_id={media_id}")
        except GraphApiError as exc:
            had_failure = True
            post["status"] = "failed"
            post["last_error"] = str(exc)
            print(f"[failed] {post['id']}: {exc}", file=sys.stderr)

    if not args.dry_run:
        save_queue(queue, queue_path)
    return 1 if had_failure else 0


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description="Manage and auto-publish @bhatnagarbuilt Instagram queue.")
    parser.add_argument("--queue", default=str(DEFAULT_QUEUE_PATH), help="Path to queue JSON file")
    parser.add_argument("--log", default=str(DEFAULT_LOG_PATH), help="Path to brand/log.md")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List queued posts")
    p_list.set_defaults(func=cmd_list)

    p_add = sub.add_parser("add", help="Add a draft post to the queue")
    p_add.add_argument("--id", required=True, help="Unique post slug (e.g. 2026-12-10-intro-reel)")
    p_add.add_argument("--type", required=True, choices=VALID_MEDIA_TYPES, help="Instagram media type")
    p_add.add_argument("--media", nargs="+", required=True, help="One or more public HTTPS media URLs")
    p_add.add_argument("--caption", default="", help="Caption text")
    p_add.add_argument("--caption-file", default="", help="Read caption from file")
    p_add.add_argument("--alt-text", default="", help="Image alt text")
    p_add.add_argument("--cover-url", default="", help="Public HTTPS cover image URL for Reels")
    p_add.add_argument("--pillar", default="", help="Content pillar (Proof, Teach, Opinion, Story, Offer)")
    p_add.add_argument("--hook", default="", help="Hook summary for brand/log.md")
    p_add.add_argument("--scheduled-at", default="", help="Optional ISO-8601 timestamp")
    p_add.set_defaults(func=cmd_add)

    p_approve = sub.add_parser("approve", help="Approve or schedule a draft post")
    p_approve.add_argument("id", help="Post ID in queue/posts.json")
    p_approve.add_argument("--at", default="", help="Schedule ISO-8601 time (e.g. 2026-12-10T19:30:00+05:30)")
    p_approve.set_defaults(func=cmd_approve)

    p_cancel = sub.add_parser("cancel", help="Revert a queued post back to draft")
    p_cancel.add_argument("id", help="Post ID in queue/posts.json")
    p_cancel.set_defaults(func=cmd_cancel)

    p_auth = sub.add_parser("check-auth", help="Verify Graph API credentials")
    p_auth.set_defaults(func=cmd_check_auth)

    p_run = sub.add_parser("run", help="Publish due scheduled/approved posts")
    p_run.add_argument("--id", default="", help="Publish only a specific approved/scheduled post ID")
    p_run.add_argument("--dry-run", action="store_true", help="Print Graph API payloads without publishing")
    p_run.set_defaults(func=cmd_run)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
