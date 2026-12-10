---
name: reel-studio
description: >-
  End-to-end generic vertical Reel and Short production pipeline for any brand, app,
  or topic on macOS, Linux, or Windows from a single prompt. Handles script hook
  scoring, human neural voiceover with word-exact sentence-grouped captions, presenter
  visuals (moving AI avatar/video when funded, local video clips, or photoreal stills
  with 2.5D motion), Remotion + video-shotcraft motion graphics, QA frame inspection,
  faststart MP4 rendering, and direct Meta Instagram Graph API publishing. Use whenever
  the user asks to generate and optionally post a promotional or educational Reel/Short
  in one shot.
---

# Reel Studio (Single-Prompt Cross-Platform Pipeline)

Generate, QA-verify, render, and optionally publish a vertical `1080x1920` (30fps)
Instagram Reel / YouTube Short from a single prompt on any device.

---

## Step 0: Preflight & Environment Bootstrap

Run `scripts/bootstrap_env.py` first to locate Node.js, npm, Chrome/Chromium, FFmpeg,
and Python `edge-tts` across macOS, Linux, or Windows, and optionally scaffold a new
Remotion project directory:

```bash
python3 scripts/bootstrap_env.py --check
python3 scripts/bootstrap_env.py --init-project ./out/reel-project
```

Never fail just because `/opt/homebrew/bin` or `~/.nvm` is missing from a shell
`PATH`; `bootstrap_env.py` prints the exact resolved binaries (`node`, `npm`, `ffmpeg`,
`chrome`, `edge_tts_python`).

---

## Step 1: Fact Grounding (No Fabrication)

1. If building for a product/app/repo, read its local `README.md`, feature docs,
   data files (e.g. JSON catalogs), and design tokens/CSS first.
2. Extract **only verified claims, numbers, screenshots, and logos**. If a requested
   metric conflicts with verified local files, ask one concise clarifying question
   instead of inventing facts.
3. Derive your palette and typography from the product's own visual tokens (e.g.
   primary surface, accent, dark contrast, mono telemetry font).

---

## Step 2: Script, Hook & Caption Quality Gate

1. Draft a ~25–32 second spoken script (`~70–85` words) with:
   - **Hook (0–3s, <= 8 words):** Front-load a concrete number/stake; echo one hook
     word in the closing CTA line for seamless replay loops.
   - **High burstiness:** Mix 2–4 word punches with 14–18 word natural sentences,
     contractions (`it's`, `you'll`, `don't`), and zero AI stock phrases.
   - **Matching IG caption:** Single clear CTA (`Comment <KEYWORD>` or `Link in bio`),
     3 niche hashtags below the fold, no unclickable URLs unless explicitly requested.
2. If `ig-reel`, `ig-caption`, and `ig-human` (or `scripts/lint_post.py`) are available,
   run them until:
   - `hookscore.py` >= 50 (aim for 75+ STRONG)
   - `detect.py` returns `PASS` (overall >= 70, every check >= 55)
   - `caption.py` returns `READY`

---

## Step 3: Voiceover + Word-Exact Sentence Captions

Run `scripts/tts_and_align.py` to generate a natural neural voiceover (female or male),
normalize loudness (`-14 LUFS`), trim leading dead air, and produce
`captions_phrases.json` grouped cleanly within sentence boundaries (no cross-sentence
word bleed):

```bash
python3 scripts/tts_and_align.py \
  --script ./script.txt \
  --out-dir ./out/reel-project/public/audio \
  --captions-out ./out/reel-project/src/captions_phrases.json \
  --voice en-US-AvaMultilingualNeural \
  --rate "+10%"
```

Common conversational voices:
- Female: `en-US-AvaMultilingualNeural` (warm), `en-US-EmmaMultilingualNeural` (bright)
- Male: `en-US-AndrewMultilingualNeural` (warm), `en-US-BrianMultilingualNeural` (crisp)

---

## Step 4: Presenter Visuals & Motion Assets

Read [presenter_modes.md](./references/presenter_modes.md) to pick the best available
presenter mode without blocking unnecessarily:

1. **Moving AI Presenter (lip-synced / I2V):** Use `invideo` (`heygen_photo_avatar`,
   `kling_avatar.std`, `seedance_2_5_flash.r2v`), `higgsfield` CLI, or Gemini video
   models **only if credits/paid plan/API key exist** (always dry-run/price first).
   If the user explicitly requests a moving/talking AI model and credits are `0`,
   report the exact gate/upgrade option rather than silently faking movement.
2. **Local Video Clip:** Transcode/normalize user-supplied `.mp4`/`.mov` presenter
   footage via `ffmpeg` into `public/video/`.
3. **Photoreal Presenter Stills + 2.5D Motion:** Generate 2–3 clean text-free `9:16`
   portraits via `image-generator` and pair with subtle push-in, floating UI cards,
   scanner reticles, and real app screenshots.

Generate physical SFX locally with zero external API keys:

```bash
python3 scripts/gen_sfx.py --out-dir ./out/reel-project/public/audio/sfx
```

---

## Step 5: Compose in Remotion (with Video-Shotcraft Patterns)

Follow [motion_templates.md](./references/motion_templates.md) and (if installed)
`video-shotcraft`, `remotion-best-practices`, `remotion-captions`, and `remotion-render`:

1. Sync scene cuts in `theme.ts` to exact speech onset timestamps from
   `captions_phrases.json`.
2. **Never rely on remote font CDNs** (`fonts.gstatic.com`) during headless renders;
   use local font files in `public/fonts/` or OS system stacks.
3. Replace raw Unicode emojis in JSX/SVG with inline crisp SVG icons so headless
   Chromium never renders missing-glyph boxes.
4. Keep persistent headlines, UI cards, and captions strictly inside the **Instagram
   safe zone** (`top: 230..1440`, `right >= 230` clearance on lower overlays).
5. **QA stills before full render:** Run `npx tsc --noEmit`, bundle once, render 5–8
   representative stills with `npx remotion still`, and visually inspect every frame
   for text overlap, cutoffs, or mis-timed captions before encoding all frames.

---

## Step 6: Render, Faststart & Publish

1. Render H.264 `1080x1920` `yuv420p` MP4 with `--browser-executable` pointing to
   the Chrome path from `bootstrap_env.py`.
2. Verify `moov` atom precedes `mdat` (or faststart automatically via
   `publish_reel_resumable.py`).
3. If the user asked to post to Instagram and `.env` has `IG_USER_ID` +
   `IG_ACCESS_TOKEN`:

```bash
python3 scripts/publish_reel_resumable.py \
  --video ./out/reel-final.mp4 \
  --caption ./caption.txt \
  --env ./.env
```

Never log into Instagram with passwords or commit generated media/tokens into generic
template repositories.
