# Instagram Manager

Open-source Instagram content creation, quality-gate linting, approval queue, carousel rendering, and Meta Graph API auto-publishing workspace for growing any brand or business on Instagram.

## Directory Layout

- `AGENTS.md` — Operating rules, quality gates, and safety boundaries.
- `SETUP.md` — Concise setup checklist (Meta App, `.env`, Chrome DevTools MCP, hosting, and publishing).
- `WALKTHROUGH.md` — Step-by-step guide covering Chrome DevTools MCP, Meta Graph API setup, and GitHub asset hosting.
- `.agents/skills/` — Local orchestrator skills (`ig-manager`, `ig-autopublish`).
- `brand/` — Brand memory templates (`app-brief.md`, `voice.md`, `profile-audit.md`, `plan.md`, `swipe.md`, `log.md`).
- `content/` — Drafted `reels/`, `carousels/` (HTML + 1080x1350 PNG/JPEG assets), `captions/`, and `stories/`.
- `queue/posts.json` — Local approval queue (`draft` -> `approved` / `scheduled` -> `published`).
- `scripts/lint_post.py` — Runs `ig-human`, `ig-caption`, and `ig-reel` quality gates.
- `scripts/render_carousel.py` — Renders `deck.html` slides to `1080x1350` PNG + JPEG via headless Chrome.
- `scripts/publish.py` — Official Meta Graph API queue manager and publisher (never stores passwords).
- `tests/test_pipeline.py` — Unit tests for validation, scheduling, rendering, publishing, and linting.

## Quick Commands

```bash
# 1. Configure credentials (.env is gitignored)
cp .env.example .env && chmod 600 .env
python3 scripts/publish.py check-auth

# 2. Lint drafts
python3 scripts/lint_post.py caption content/captions/<slug>.txt --keywords "<k1>,<k2>" --strict
python3 scripts/lint_post.py reel content/reels/<slug>.txt --target 30 --strict

# 3. Render 1080x1350 PNG + JPEG slides from an HTML carousel deck
python3 scripts/render_carousel.py content/carousels/<slug>/deck.html

# 4. Queue, approve, dry-run, and publish (requires public HTTPS .jpg/.mp4 URLs)
python3 scripts/publish.py add --id <slug> --type CAROUSEL --media https://.../slide-01.jpg https://.../slide-02.jpg --caption-file content/captions/<slug>.txt
python3 scripts/publish.py approve <slug>
python3 scripts/publish.py run --id <slug> --dry-run
python3 scripts/publish.py run --id <slug>

# 5. Run tests
python3 -m unittest discover -s tests -v
```
