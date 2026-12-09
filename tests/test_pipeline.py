#!/usr/bin/env python3
"""Tests for scripts/publish.py and scripts/lint_post.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lint_post  # noqa: E402
import publish  # noqa: E402
import render_carousel  # noqa: E402


class FakeGraphClient(publish.GraphApiClient):
    """In-memory mock of GraphApiClient for testing container & publish calls."""

    def __init__(self) -> None:
        super().__init__(user_id="17841400000000000", access_token="test-token")
        self.calls: list[tuple[str, str, dict]] = []
        self._counter = 0

    def request(self, method: str, path: str, params: dict | None = None) -> dict:
        self.calls.append((method, path, dict(params or {})))
        if method == "POST" and path.endswith("/media"):
            self._counter += 1
            return {"id": f"container_{self._counter}"}
        if method == "GET":
            return {"status_code": "FINISHED", "status": "Finished"}
        if method == "POST" and path.endswith("/media_publish"):
            return {"id": f"published_{params['creation_id']}"}
        raise AssertionError(f"Unexpected call: {method} {path}")


class TestPublishPipeline(unittest.TestCase):
    def test_validate_post_rules(self) -> None:
        bad_http = {
            "media_type": "IMAGE",
            "media_urls": ["http://insecure.example.com/a.png"],
        }
        self.assertTrue(any("https://" in e for e in publish.validate_post(bad_http)))

        bad_carousel = {
            "media_type": "CAROUSEL",
            "media_urls": ["https://cdn.example.com/1.png"],
        }
        self.assertTrue(any("2 to 10" in e for e in publish.validate_post(bad_carousel)))

        good_reel = {
            "media_type": "REELS",
            "media_urls": ["https://cdn.example.com/clip.mp4"],
            "cover_url": "https://cdn.example.com/cover.jpg",
        }
        self.assertEqual(publish.validate_post(good_reel), [])

    def test_due_scheduling_logic(self) -> None:
        now = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
        past = (now - timedelta(minutes=5)).isoformat()
        future = (now + timedelta(hours=2)).isoformat()

        self.assertFalse(publish.is_due({"status": "draft"}, now))
        self.assertTrue(publish.is_due({"status": "approved"}, now))
        self.assertTrue(publish.is_due({"status": "scheduled", "scheduled_at": past}, now))
        self.assertFalse(publish.is_due({"status": "scheduled", "scheduled_at": future}, now))

    def test_carousel_publish_and_log_append(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            queue_path = tmp_dir / "posts.json"
            log_path = tmp_dir / "log.md"
            log_path.write_text(
                "| Date | Queue ID | Type | Pillar | Topic / Hook | Status | Media ID | Notes / Results |\n"
                "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
                "| _(no posts published via pipeline yet)_ | - | - | - | - | - | - | - |\n",
                encoding="utf-8",
            )

            rc = publish.main([
                "--queue", str(queue_path),
                "add",
                "--id", "2026-12-10-carousel",
                "--type", "CAROUSEL",
                "--media", "https://cdn.example.com/s1.png", "https://cdn.example.com/s2.png",
                "--caption", "How I cut Android app startup in half.\n\nComment APP to try it.",
                "--pillar", "Teach",
                "--hook", "Cut Android startup by 50%",
            ])
            self.assertEqual(rc, 0)

            rc = publish.main(["--queue", str(queue_path), "approve", "2026-12-10-carousel"])
            self.assertEqual(rc, 0)

            rc = publish.main(["--queue", str(queue_path), "run", "--dry-run"])
            self.assertEqual(rc, 0)

            fake_client = FakeGraphClient()
            with mock.patch.object(publish, "_client_from_env", return_value=fake_client):
                rc = publish.main(["--queue", str(queue_path), "--log", str(log_path), "run"])
            self.assertEqual(rc, 0)

            saved = json.loads(queue_path.read_text(encoding="utf-8"))
            post = saved["posts"][0]
            self.assertEqual(post["status"], "published")
            self.assertEqual(post["published_media_id"], "published_container_3")

            log_text = log_path.read_text(encoding="utf-8")
            self.assertIn("2026-12-10-carousel", log_text)
            self.assertNotIn("no posts published via pipeline yet", log_text)

    def test_failed_publish_marks_failed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            queue_path = tmp_dir / "posts.json"
            publish.main([
                "--queue", str(queue_path),
                "add",
                "--id", "bad-reel",
                "--type", "REELS",
                "--media", "https://cdn.example.com/bad.mp4",
                "--caption", "Test reel",
            ])
            publish.main(["--queue", str(queue_path), "approve", "bad-reel"])

            failing_client = FakeGraphClient()
            with mock.patch.object(failing_client, "publish_container", side_effect=publish.GraphApiError("API 400")):
                with mock.patch.object(publish, "_client_from_env", return_value=failing_client):
                    rc = publish.main(["--queue", str(queue_path), "run"])
            self.assertEqual(rc, 1)
            saved = json.loads(queue_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["posts"][0]["status"], "failed")
            self.assertIn("API 400", saved["posts"][0]["last_error"])


class TestLintWrapper(unittest.TestCase):
    def test_lint_caption_and_reel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            cap = tmp_dir / "cap.txt"
            cap.write_text(
                "I spent 4 hours hunting a bug in my Android app.\n\n"
                "Turned out a single coroutine was blocking the main thread on startup.\n"
                "Fixed it in 3 lines and launch time dropped from 1.8s to 0.4s.\n\n"
                "Comment APP if you want the Play Store link.\n\n"
                "#androiddev #indiedev #appbuilder",
                encoding="utf-8",
            )
            rc = lint_post.main(["caption", str(cap), "--keywords", "android app"])
            self.assertEqual(rc, 0)

            reel = tmp_dir / "reel.txt"
            reel.write_text(
                "My Android app took 1.8 seconds to open until I deleted 3 lines.\n"
                "Users don't wait two seconds for a utility app.\n"
                "I profiled startup at 2am and found a blocking disk read.\n"
                "Moved it off the main thread and launch time hit 0.4s.\n"
                "Try the build from my bio and tell me if it feels instant.",
                encoding="utf-8",
            )
            rc = lint_post.main(["reel", str(reel), "--target", "20"])
            self.assertEqual(rc, 0)

    def test_count_slides_and_check_auth_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "deck.html"
            deck.write_text(
                '<section data-slide="1"></section><section data-slide="2"></section>',
                encoding="utf-8",
            )
            self.assertEqual(render_carousel.count_slides(deck), 2)

        fb_client = publish.GraphApiClient(
            user_id="17841400000000000",
            access_token="tok",
            api_base="https://graph.facebook.com/v21.0",
        )
        with mock.patch.object(fb_client, "request", return_value={"id": "17841400000000000"}) as req_mock:
            fb_client.check_auth()
        req_mock.assert_called_once_with("GET", "17841400000000000", {"fields": "id,username,name"})

        ig_client = publish.GraphApiClient(
            user_id="17841400000000000",
            access_token="tok",
            api_base="https://graph.instagram.com/v21.0",
        )
        with mock.patch.object(ig_client, "request", return_value={"id": "17841400000000000"}) as req_mock:
            ig_client.check_auth()
        req_mock.assert_called_once_with("GET", "17841400000000000", {"fields": "id,username,account_type"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
