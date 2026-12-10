# Presenter Visuals Decision Tree

Pick the highest-fidelity presenter mode supported by the user's current environment
and account balance.

## Mode A: True Moving / Talking AI Presenter
Use when the user asks for a moving or lip-synced model AND a funded video backend
is available:
1. **invideo MCP (`invideo_invideo`):**
   - Check `current_user` first (`credits_remaining`, `plan`).
   - If funded, prefer `heygen_photo_avatar` (`~2.4 credits/s`), `kling_avatar.std`
     (`~2.2 credits/s`), or `seedance_2_5_flash.r2v` (`~3.2–7.4 credits/s`).
   - Always run `generate` with `dry_run: true` first, report estimated cost, and
     pass `max_credits` + `idempotency_key`.
   - If `free_generation_gate` is returned, **do not retry or switch models**;
     surface the returned upgrade URL clearly and stop or ask how to proceed.
2. **Higgsfield CLI (`higgsfield`):**
   - Check `higgsfield account status` first. If credits > 0, animate clean `9:16`
     presenter portraits via Image-to-Video / Soul models.
3. **Gemini Video (`gemini-omni-1.2-flash` / Veo):**
   - Check if `GEMINI_API_KEY` or configured SDK access is available.

## Mode B: Real Video Clips Supplied Locally
If the user provides `.mp4` / `.mov` presenter clips:
1. Probe duration/streams via `ffprobe`/`ffmpeg`.
2. Normalize to `1080x1920` `30fps` `yuv420p` (`-an` if replacing audio with neural
   TTS, or keep dialogue audio if clean) inside `public/video/`.
3. Embed in Remotion using `<OffthreadVideo>` / `<Video>`.

## Mode C: Photoreal Stills + 2.5D Remotion Motion
Use when no paid video generation credits are available AND the user agrees to
animated still presenter visuals:
1. Generate 2–3 consistent, **zero-text** `9:16` presenter portraits via
   `image-generator` (matching product palette and clean safe-zone framing).
2. Animate cleanly with eased scale push-ins, floating frosted UI cards, laser
   reticles, and real app screen mockups.
