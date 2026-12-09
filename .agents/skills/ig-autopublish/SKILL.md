---
name: ig-autopublish
description: >-
  Manages the approval queue and official Meta Instagram Graph API auto-publish
  pipeline for @bhatnagarbuilt. Use when the user wants to set up Instagram API
  credentials, queue a post, schedule a post, dry-run the publisher, or run
  scheduled publishing.
---

# Instagram Auto-Publish Pipeline

Publishes approved or due scheduled posts (`IMAGE`, `CAROUSEL`, `REELS`, `STORIES`) via `scripts/publish.py` using the official Meta Instagram Graph API.

## One-Time Setup Checklist

1. **Switch `@bhatnagarbuilt` to a Professional Account (Creator or Business)** in the Instagram app (`Settings -> Account type and tools`).
2. **Create `.env`** from `.env.example`:
   - `IG_API_BASE` (`https://graph.instagram.com/v21.0` for Instagram Login or `https://graph.facebook.com/v21.0` for Facebook Login)
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`
3. **Verify credentials:**
   ```bash
   python3 scripts/publish.py check-auth
   ```
4. **Public media hosting:** Meta's Graph API fetches media from public `https://` URLs. Upload rendered carousel PNGs or Reel MP4s to your CDN/bucket (e.g., Cloudflare R2, S3, or Vercel Blob) before queuing.

## Queue & Publish Workflow

1. **Stage a draft:**
   ```bash
   python3 scripts/publish.py add \
     --id 2026-12-10-intro-reel \
     --type REELS \
     --media "https://cdn.example.com/reels/intro.mp4" \
     --caption-file content/captions/intro.txt \
     --pillar Story \
     --hook "Why I built this Android app"
   ```
2. **Inspect & dry-run:**
   ```bash
   python3 scripts/publish.py list
   python3 scripts/publish.py approve 2026-12-10-intro-reel --at "2026-12-10T19:30:00+05:30"
   python3 scripts/publish.py run --id 2026-12-10-intro-reel --dry-run
   ```
3. **Publish due posts (or run on a recurring `/schedule` or `cron`):**
   ```bash
   python3 scripts/publish.py run
   ```

## Safety Rules

- Never store Instagram passwords or automate browser logins.
- Never approve a post that has not passed `scripts/lint_post.py`.
- Leave failed posts in `queue/posts.json` (`status: "failed"`) and inspect `last_error` before retrying.
