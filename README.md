# @bhatnagarbuilt — Instagram Social Media Manager

Automated content creation, linting, approval-queue, and Meta Graph API publishing workspace for your Instagram account Automation. 

## Directory Layout

- `AGENTS.md` — Core rules, quality gates, and safety boundaries.
- `SETUP.md` — Concise setup checklist (Meta App, `.env`, Chrome DevTools, hosting, and publishing).
- `WALKTHROUGH.md` — Complete step-by-step walkthrough covering every MCP, Chrome, Meta, and GitHub step with explanations.
- `.agents/skills/` — Local orchestrator skills (`ig-manager`, `ig-autopublish`).
- `brand/` — Brand memory (`app-brief.md`, `voice.md`, `profile-audit.md`, `plan.md`, `swipe.md`, `log.md`).
- `content/` — Drafted `reels/`, `carousels/` (HTML + 1080x1350 PNGs), `captions/`, and `stories/`.
- `queue/posts.json` — Local approval queue (`draft` -> `approved` / `scheduled` -> `published`).
- `scripts/lint_post.py` — Runs `ig-human`, `ig-caption`, and `ig-reel` quality gates.
- `scripts/render_carousel.py` — Renders `deck.html` slides to `1080x1350` PNGs via headless Chrome.
- `scripts/publish.py` — Official Meta Graph API queue manager and publisher (never stores passwords).
- `tests/test_pipeline.py` — Unit tests for validation, scheduling, publishing, and linting.

## Quick Commands

```bash
# Verify Meta Graph API credentials (.env is gitignored and chmod 600)
python3 scripts/publish.py check-auth

# Run quality gates on drafts
python3 scripts/lint_post.py caption content/captions/<slug>.txt --keywords "<k1>,<k2>" --strict
python3 scripts/lint_post.py reel content/reels/<slug>.txt --target 30 --strict

# Render 1080x1350 PNG slides from an HTML carousel deck
python3 scripts/render_carousel.py content/carousels/<slug>/deck.html

# Queue, approve, dry-run, and publish (requires public HTTPS media URLs)
python3 scripts/publish.py add --id <slug> --type CAROUSEL --media https://... --caption-file content/captions/<slug>.txt
python3 scripts/publish.py approve <slug>
python3 scripts/publish.py run --id <slug> --dry-run
python3 scripts/publish.py run --id <slug>

# Run test suite
python3 -m unittest discover -s tests -v
```

## Security Notes

- `.env` holds `IG_USER_ID` and `IG_ACCESS_TOKEN`, is listed in `.gitignore`, and is restricted to owner-only permissions (`chmod 600 .env`).
- Only `approved` or due `scheduled` posts in `queue/posts.json` are eligible for publishing.
