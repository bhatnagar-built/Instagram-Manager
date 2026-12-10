# Motion Graphics & Safe-Zone Guidelines (1080x1920 Vertical)

## 1. Instagram Reels Safe Zone
- **Frame:** `1080 x 1920` (`30fps`).
- **Top clearance (`y < 230px`):** Covered by camera/Reels header on mobile. Keep all
  badges and headlines at `top >= 230px`.
- **Bottom clearance (`y > 1440px`):** Covered by account name, audio ticker, and
  multi-line caption overlay. Keep captions between `top: 1230px` and `1430px`.
- **Right action rail (`x >= 860px` on lower half):** Covered by Like, Comment,
  Repost, Share buttons. Leave `right: 230px` margin on lower-half caption pills and
  cards.

## 2. Typography & Readability (Q11)
- **Hook & hero headlines:** `56px–78px` bold (`800–900` weight), tight tracking
  (`-0.02em`), paired with dark/light contrast scrims (`>= 4.5:1`).
- **Captions (`@remotion/captions` / `captions_phrases.json`):** `54px–58px` bold,
  2–4 words per card, active spoken word highlighted in accent color, strictly
  sentence-bounded so adjacent sentences never bleed together.
- **Metadata / stats / labels:** `>= 26px–34px` monospace (`tabular-nums`).

## 3. Core Scene Patterns (Video-Shotcraft Inspired)
1. **Hook -> Stake (`0s–6s`):** Presenter medium portrait with slow `1.0 -> 1.07`
   push-in (zero handheld shake) + Frame-1 hook card -> animated `DigitRoll` problem
   card.
2. **Product Action / Scan (`6s–11s`):** Presenter action frame + corner reticle
   brackets + sweeping scan laser + spring-in live breakdown card.
3. **Proof / Catalog (`11s–17s`):** Light contrast studio surface (`#FFFFFF -> tint`)
   + `DigitRoll` odometer counter + non-uniform accelerating dealing card stack
   (`R2`) -> gliding 2.5D real app UI screenshots.
4. **Architecture / Offline / Differentiator (`17s–25s`):** Deep dark brand surface
   for contrast (`Q7`) + animated SVG data-flow packet + 3-column telemetry strip +
   real-world scenario cards.
5. **Ensemble Finale (`25s–30s`):** Split hero presenter card + live app dashboard +
   brand wordmark + high-contrast store CTA pill holding still for `>= 1.0s` (`R1`).

## 4. Audio Mix & Rendering Rules
- Narration at `1.0` normalized to `-14 LUFS`, leading silence removed.
- BGM ducked to `0.11–0.14` behind speech, rising to `0.22` during final hold and
  fading out cleanly over the last `0.8s`.
- Real physical SFX (`whoosh`, `shutter`, `lock`, `impact`) placed centrally at scene
  cut frames — never 8-bit game bleeps.
- **No external network calls at render time:** Do not use remote font CDNs or
  un-cached remote URLs inside Remotion components.
