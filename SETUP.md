# Complete Setup Guide — `@bhatnagarbuilt` Instagram Social Media Manager

End-to-end instructions and required configuration to set up, secure, and run this automated Instagram pipeline from scratch.

---

## 1. Prerequisites

- **OS:** macOS (required for the default Chrome path `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` in `scripts/render_carousel.py`).
- **Python:** Python 3.10+ with Pillow (`pip install pillow`) for image verification.
- **Git:** Configured with your GitHub account (`bhatnagar-built`).
- **Global `ig-*` Skills:** Installed under `~/.gemini/config/skills/` (`ig-profile`, `ig-plan`, `ig-viral`, `ig-reel`, `ig-carousel`, `ig-caption`, `ig-story`, `ig-human`, `ig-comment`, `ig-reply`, `ig-dm`, `ig-repurpose`, `ig-audit`), plus local workspace skills in `.agents/skills/` (`ig-manager`, `ig-autopublish`).
- **Instagram Account:** Switched to a **Professional account** (**Creator** or **Business**) in Instagram (`Settings -> Account type and tools -> Switch to professional account`).

---

## 2. Repository & Secret Hygiene

1. Clone or initialize the repository in your working directory:
   ```bash
   git clone https://github.com/bhatnagar-built/Instagram-Manager.git
   cd Instagram-Manager
   ```
2. Create `.env` from `.env.example` and restrict permissions to owner-only:
   ```bash
   cp .env.example .env
   chmod 600 .env
   ```
3. Confirm `.gitignore` excludes `.env` and `.env.local` before every commit:
   ```bash
   git status --short
   ```
   Never commit access tokens, App Secrets, or passwords into tracked files or `brand/` docs.

---

## 3. Meta Developer App & Graph API Credentials (`.env`)

### A. Register & Create the Meta App
1. Sign into **Meta for Developers** (`https://developers.facebook.com/`) with a Facebook account and complete **Get Started -> Developer -> Complete Registration**.
2. Go to **My Apps -> Create App**:
   - **App name:** e.g., `bhatnagarbuilt`
   - **Use cases:** Filter by **Content management** and select **Manage messaging & content on Instagram** (or **Other -> Business**).

### B. Link a Business Portfolio & Instagram Account
1. Open your app's **Use cases -> Manage messaging & content on Instagram -> Customize -> API setup with Unified login**.
2. Click **`+ Business portfolio`** to create or select your Business Portfolio (e.g., `Bhatnagar Built`).
3. In **Meta Business Suite (`business.facebook.com/settings`) -> Accounts -> Instagram accounts**, click **Add -> Connect your Instagram account** and sign into `@bhatnagarbuilt`.
   - Note the `selected_asset_id` in the URL (`178414...`) — this is your `IG_USER_ID`.

### C. Add Instagram Tester & Generate System User Token
1. Under **1. Configure your app** (`API setup with Unified login`), click **Create new configuration** for **Instagram API (unified login)**.
2. Under **2. Generate access tokens**, click **Roles** (or **App roles -> Roles -> Add people**), choose **Instagram Tester**, and add `@bhatnagarbuilt`.
3. In Instagram Web (`https://www.instagram.com/accounts/manage_access/` -> **Tester invitations**), click **Accept** on the app invite.
4. Back in **2. Generate access tokens**, generate your token with:
   - `instagram_basic`
   - `instagram_content_publish`
   - `instagram_manage_comments`
   - `instagram_manage_messages`

### D. Fill `.env` and Verify
Set the matching API base URL in `.env`:
- **Unified Login / Facebook Login (`EAA...` tokens):**
  ```env
  IG_API_BASE=https://graph.facebook.com/v21.0
  IG_USER_ID=<your_178414_instagram_id>
  IG_ACCESS_TOKEN=<your_token>
  MEDIA_PUBLIC_BASE_URL=<optional_https_base_url>
  ```
- **Instagram Login (`IGAA...` tokens):**
  ```env
  IG_API_BASE=https://graph.instagram.com/v21.0
  IG_USER_ID=<your_ig_user_id>
  IG_ACCESS_TOKEN=<your_token>
  ```

Verify connectivity:
```bash
python3 scripts/publish.py check-auth
```
Expected output:
```json
Authenticated: {
  "id": "17841461063642770",
  "name": "Abhishek Bhatnagar",
  "username": "bhatnagarbuilt"
}
```

---

## 4. Chrome DevTools MCP Setup (Optional for Live Browser Inspection)

If you use the `chrome-devtools` MCP (`--autoConnect`) alongside your workspace:
1. Open your main Google Chrome window and navigate to `chrome://inspect/#remote-debugging`.
2. Check **Allow remote debugging for this browser instance**.
3. On macOS, open **System Settings -> Privacy & Security -> Full Disk Access**, add your host app (**Antigravity** / terminal), and toggle it **ON** (prevents `EPERM` when reading `~/Library/Application Support/Google/Chrome/DevToolsActivePort`).
4. Verify connection with the `list_pages` MCP tool.

*(Security boundary: never automate password logins or bypass CAPTCHAs; use `scripts/publish.py` for publishing.)*

---

## 5. Brand Memory & Content Pipeline

Populate these workspace files before generating posts (`AGENTS.md` enforces reading them first):
- `brand/app-brief.md` — App name (`CalStreak`), Play Store URL (`https://play.google.com/store/apps/details?id=com.abhishekbhatnagar.calstreak`), target audience, features, proof points, and search keywords.
- `brand/voice.md` — Tone rules and banned phrases.
- `brand/profile-audit.md` — Current 100-point profile score and bio/name copy.
- `brand/plan.md` — Weekly posting cadence and 10-account engagement list.
- `brand/swipe.md` — Niche outlier hooks (`ig-viral`).
- `brand/log.md` — Published post history (prevents repeating themes within 14 days).

---

## 6. Daily / Weekly Operating Workflow

1. **Draft & Lint (Quality Gate):**
   ```bash
   python3 scripts/lint_post.py caption content/captions/<slug>.txt --keywords "<kw1>,<kw2>" --strict
   python3 scripts/lint_post.py reel content/reels/<slug>.txt --target 30 --strict
   python3 scripts/lint_post.py text content/carousels/<slug>.md --strict
   ```
   `detect.py` must return `PASS` (overall 70+, no check under 55) and Reel hooks must score `50+` in `hookscore.py`.

2. **Render Carousel Slides (`1080x1350`):**
   ```bash
   python3 scripts/render_carousel.py content/carousels/<slug>/deck.html
   ```

3. **Host Media at Public `https://` URLs:**
   Meta's Graph API fetches media over public HTTPS (`image/jpeg` `.jpg` for feed images/carousels, `.mp4` for Reels/Stories).
   - Host assets on Cloudflare R2, AWS S3, Vercel Blob, or commit `.jpg`/`.mp4` assets to a public GitHub repo (`https://raw.githubusercontent.com/bhatnagar-built/Instagram-Manager/main/...`) and verify `HTTP/2 200` via `curl -sI <url>`.

4. **Queue, Approve, Dry-Run & Publish:**
   ```bash
   # Stage as draft
   python3 scripts/publish.py add \
     --id <slug> \
     --type CAROUSEL \
     --media https://.../slide-01.jpg https://.../slide-02.jpg \
     --caption-file content/captions/<slug>.txt \
     --pillar Opinion \
     --hook "<short hook>"

   # Approve immediately or schedule
   python3 scripts/publish.py approve <slug> --at "2026-12-10T19:30:00+05:30"

   # Mandatory dry-run before live publish
   python3 scripts/publish.py run --id <slug> --dry-run

   # Publish due approved/scheduled posts (appends to brand/log.md)
   python3 scripts/publish.py run
   ```

5. **Run Test Suite:**
   ```bash
   python3 -m unittest discover -s tests -v
   ```
