---
name: ig-manager
description: >-
  Orchestrates end-to-end Instagram social media management from strategy and
  weekly planning through scripting, carousel creation, humanization linting,
  queuing, and auto-publishing. Use when the user asks to run their Instagram
  workflow, plan content, write a post, or manage their social media calendar.
---

# Instagram Social Media Manager

Run the full content lifecycle for the Instagram account configured in `brand/`.

## Loop

1. **Read workspace memory first:**
   - `brand/app-brief.md`
   - `brand/voice.md`
   - `brand/plan.md`
   - `brand/swipe.md`
   - `brand/log.md`
2. **Route to the right specialist skill:**
   - Profile review -> `ig-profile`
   - Weekly calendar -> `ig-plan`
   - Viral niche research -> `ig-viral` (save to `brand/swipe.md`)
   - Reel hook + script + beats -> `ig-reel`
   - 1080x1350 carousel deck -> `ig-carousel`
   - Caption + search keywords -> `ig-caption`
   - Daily Stories -> `ig-story`
   - Outbound comments / replies / DMs -> `ig-comment`, `ig-reply`, `ig-dm`
   - Post-mortem analytics -> `ig-audit`
3. **Run the quality gate before presenting or queuing:**
   ```bash
   python3 scripts/lint_post.py caption content/captions/<file>.txt --keywords "<kw1>,<kw2>" --strict
   python3 scripts/lint_post.py reel content/reels/<file>.txt --target 30 --strict
   ```
   Clean mechanical tells with `--fix` if needed, and rewrite flagged structural tells by hand until `detect.py` returns `PASS`.
4. **Render, stage & schedule via `ig-autopublish`:**
   - Render HTML carousel slides to `1080x1350` PNG + JPEG with `scripts/render_carousel.py`.
   - Save approved drafts into `queue/posts.json` with `scripts/publish.py add`.
   - Always preview with `scripts/publish.py run --dry-run` before approving/publishing.
5. **Update `brand/log.md`** whenever a post is published or an experiment wraps up.
