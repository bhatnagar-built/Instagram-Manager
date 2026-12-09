# Step-by-Step Walkthrough: Setting Up `@bhatnagarbuilt` Instagram Automation + Chrome DevTools MCP

This is the complete, chronological walkthrough of every step we followed to set up Chrome DevTools MCP, audit and update the Instagram profile, configure the Meta Graph API, build and lint a carousel, and back everything up safely to GitHub.

---

## Phase 1 — Connect Chrome DevTools MCP (`chrome-devtools-plugin`)

The `chrome-devtools` MCP server (`chrome-devtools-plugin` v1.14.0) runs with `--autoConnect`, which connects to your **main** Google Chrome profile by reading:
`~/Library/Application Support/Google/Chrome/DevToolsActivePort`

### Step 1.1: Why launching a separate `--user-data-dir` window doesn't connect `--autoConnect`
If you run:
```bash
open -a "Google Chrome" --args --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug
```
two things happen on macOS:
1. Without `-n`, macOS ignores `--args` if Chrome is already running and just focuses the existing Chrome window.
2. Even with `open -n -a "Google Chrome" --args --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug`, that opens a **second, logged-out** Chrome instance listening on `localhost:9222` — while the `chrome-devtools` MCP (`--autoConnect`) still checks your **original** Chrome profile folder (`~/Library/Application Support/Google/Chrome/DevToolsActivePort`) and fails with `ENOENT`.

*(Note: That second `/tmp/chrome-debug` window is still handy if you want an isolated browser session for Meta/Facebook setup without mixing cookies.)*

### Step 1.2: Enable Remote Debugging in Your Main Chrome Window
1. Click your **main Google Chrome** window (where you are signed into Instagram and GitHub).
2. Press `Cmd + T` to open a new tab.
3. Navigate to:
   ```text
   chrome://inspect/#remote-debugging
   ```
4. Check **Allow remote debugging for this browser instance** (Chrome starts a local DevTools server and writes `DevToolsActivePort`).

### Step 1.3: Fix macOS `EPERM` Permission Denied on `DevToolsActivePort`
When you first test `list_pages` in `chrome-devtools` MCP, macOS may block it with:
`EPERM: operation not permitted, open '~/Library/Application Support/Google/Chrome/DevToolsActivePort'`

To fix this:
1. Open **Apple menu () -> System Settings -> Privacy & Security**.
2. Notice **Files & Folders** only lists folders like `Documents` for your host app — it does not expose Chrome's `Application Support` folder.
3. Go back to **Privacy & Security -> Full Disk Access**, click **`+`**, select **Antigravity** (or your host IDE/terminal), toggle it **ON**, and **Quit & Reopen** when prompted.
4. Test the MCP connection with `list_pages` — it should now list all open tabs in your main Chrome window.

---

## Phase 2 — Audit & Update the Instagram Profile (`ig-profile`)

### Step 2.1: Score & Plan Profile Fixes
1. Read workspace memory first (`AGENTS.md`, `brand/app-brief.md`, `brand/voice.md`, `brand/plan.md`, `brand/log.md`, `brand/profile-audit.md`).
2. Score the profile against `~/.gemini/config/skills/ig-profile/rubric.json` (12 items, 100 points):
   - **Name field** (30 chars, indexed by Instagram search) -> `Abhishek | Android Dev`
   - **Bio** (150 chars, who it's for + voice + single Google Play CTA) -> linted with `scripts/lint_post.py text`
   - **Account Type** -> Verify Instagram is a **Professional** account (**Creator** or **Business**) under **Settings -> Your insights and tools -> Professional account / Creator tools and controls**.
   - **Single Link** -> Keep one Play Store URL (`https://play.google.com/store/apps/details?id=com.abhishekbhatnagar.calstreak`).

### Step 2.2: Apply Bio Update via Chrome DevTools MCP
*(Important safety rule: never automate password logins or bypass login screens — only use an already-authenticated session in your own browser.)*
1. Open `https://www.instagram.com/accounts/edit/` in the connected Chrome tab.
2. Note: Instagram's web **Edit Profile** page lets you edit **Bio**, while **Name** (`Abhishek | Android Dev`) must be updated in the Instagram mobile app or Accounts Centre.
3. Because Instagram's Bio box is a controlled React `<textarea>`, `fill` alone can append to existing text; set the value cleanly via `HTMLTextAreaElement.prototype.value` + `input`/`change` events (or select-all & replace), confirm the character counter (`98 / 150`), and click **Submit**.
4. Navigate back to `https://www.instagram.com/bhatnagarbuilt/` and snapshot to verify the live bio.

---

## Phase 3 — Set Up Meta Developer App & Instagram Graph API

### Step 3.1: Meta Developer Account & App Creation
1. Open `https://developers.facebook.com/` (sign in with a Facebook account; `/apps/` shows `Page Not Found` until developer registration is completed).
2. Click **Get Started** -> accept terms -> verify phone/email -> select **Developer** -> **Complete Registration**.
3. Go to **All apps (`https://developers.facebook.com/apps/`) -> Create App**:
   - **App name:** `bhatnagarbuilt`
   - **Use cases:** Filter by **Content management** -> select **Manage messaging & content on Instagram** -> **Next**.

### Step 3.2: Business Portfolio & Instagram Account Connection
1. Open **Use cases -> Manage messaging & content on Instagram -> Customize -> API setup with Unified login**.
2. Meta requires a Business Portfolio for Unified Login (`Business portfolio selection is mandatory`):
   - Click **`+ Business portfolio`** -> **Create a business portfolio** (e.g., `Bhatnagar Built`) -> **Create portfolio**.
3. In **Meta Business Suite (`business.facebook.com/settings`) -> Accounts -> Instagram accounts**:
   - Click **Add -> Connect your Instagram account** and sign into `@bhatnagarbuilt`.
   - Note `selected_asset_id` in the URL (e.g. `17841461063642770`) — this is your `IG_USER_ID`.

### Step 3.3: Instagram Tester Role & System User Token (`IG_ACCESS_TOKEN`)
1. Back in **API setup with Unified login**:
   - Under **1. Configure your app**, click **Create new configuration** to create an **Instagram API (unified login)** configuration (produces a `Configuration ID`).
   - Under **2. Generate access tokens**, click **Roles** (or **App roles -> Roles -> Add people**), select **Instagram Tester**, search for `@bhatnagarbuilt`, and click **Add**.
2. Accept the Tester Invitation on Instagram:
   - Open `https://www.instagram.com/accounts/website_permissions/` -> **Apps and websites** (`https://www.instagram.com/accounts/manage_access/`) -> **Tester invitations** tab -> click **Accept** on your app (`bhatnagarbuilt-IG`).
3. Refresh the **API setup with Unified login** tab and generate the token under **2. Generate access tokens** with scopes:
   - `instagram_basic`
   - `instagram_content_publish`
   - `instagram_manage_comments`
   - `instagram_manage_messages`

---

## Phase 4 — Configure `.env`, Permissions & Test `publish.py`

### Step 4.1: Populate `.env` and Lock Permissions
1. Copy the template and restrict permissions:
   ```bash
   cp .env.example .env
   chmod 600 .env
   ```
2. Set `IG_API_BASE` based on your token type:
   - Tokens starting with `EAA...` (Unified Login / Facebook Login) use `graph.facebook.com`:
     ```env
     IG_API_BASE=https://graph.facebook.com/v21.0
     IG_USER_ID=17841461063642770
     IG_ACCESS_TOKEN=<your_token>
     MEDIA_PUBLIC_BASE_URL=
     ```
   - Tokens starting with `IGAA...` (direct Instagram Login) use `graph.instagram.com`:
     ```env
     IG_API_BASE=https://graph.instagram.com/v21.0
     IG_USER_ID=<your_ig_user_id>
     IG_ACCESS_TOKEN=<your_token>
     MEDIA_PUBLIC_BASE_URL=
     ```

### Step 4.2: Verify Graph API Connection & Pipeline Tests
Run:
```bash
python3 -m unittest discover -s tests -v
python3 scripts/publish.py check-auth
```
*(Note: `scripts/publish.py` checks `id,username,name` when `graph.facebook.com` is in `IG_API_BASE`, and `id,username,account_type` when `graph.instagram.com` is in `IG_API_BASE`, avoiding `(#100) Tried accessing nonexisting field (account_type)`.)*

---

## Phase 5 — Create, Lint, Render & Queue Content

1. **Draft & Lint Carousel Copy and Caption (`ig-carousel`, `ig-caption`, `ig-human`):**
   ```bash
   python3 scripts/lint_post.py text content/carousels/<slug>.md --strict
   python3 scripts/lint_post.py caption content/captions/<slug>.txt --keywords "<kw1>,<kw2>,<kw3>" --strict
   ```
   Both must pass `detect.py` (`PASS`, overall 70+, no check below 55) and `caption.py` (`READY`).

2. **Render `1080x1350` Carousel Slides:**
   ```bash
   python3 scripts/render_carousel.py content/carousels/<slug>/deck.html
   ```
   *(Important: Meta's Graph API `image_url` requires public `https://` URLs in **JPEG** (`.jpg`) format for feed/carousel posts, whereas `.png` fails container creation.)*

3. **Queue, Approve, Dry-Run & Publish:**
   ```bash
   python3 scripts/publish.py add \
     --id <slug> \
     --type CAROUSEL \
     --media https://.../slide-01.jpg https://.../slide-02.jpg \
     --caption-file content/captions/<slug>.txt \
     --pillar Opinion \
     --hook "<hook>"

   python3 scripts/publish.py approve <slug>
   python3 scripts/publish.py run --id <slug> --dry-run
   python3 scripts/publish.py run --id <slug>
   ```

---

## Phase 6 — Push Safely to a Public GitHub Repo (`bhatnagar-built`)

1. **Verify zero secrets in tracked files** before initializing or pushing:
   ```bash
   git status --short
   git grep -n -E "EAA[A-Za-z0-9]{10,}|IG_ACCESS_TOKEN=.+"
   ```
   Confirm `.env` is ignored by `.gitignore`.

2. **Initialize & Commit Locally:**
   ```bash
   git init
   git add -A
   git commit -m "Set up @bhatnagarbuilt Instagram social media manager pipeline"
   ```

3. **Create the Public GitHub Repo (`github.com/new` via Chrome DevTools MCP or browser):**
   - Owner: `bhatnagar-built`
   - Repository name: `Instagram-Manager`
   - Visibility: `Public`
   - Leave `Add README`, `.gitignore`, and `license` unchecked so the remote starts empty.

4. **Push `main`:**
   ```bash
   git remote add origin https://github.com/bhatnagar-built/Instagram-Manager.git
   git branch -M main
   GIT_TERMINAL_PROMPT=0 git push -u origin main
   ```

5. **Verify Public Raw Asset Access:**
   ```bash
   curl -sI "https://raw.githubusercontent.com/bhatnagar-built/Instagram-Manager/main/content/carousels/2026-12-10-why-calorie-apps-fail/slide-01.png"
   ```
   Should return `HTTP/2 200`.
