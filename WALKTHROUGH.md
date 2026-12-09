# Step-by-Step Walkthrough: Chrome DevTools MCP + Meta Graph API

A concise, end-to-end walkthrough for anyone setting up this Instagram Manager from scratch.

---

## 1. Connect Chrome DevTools MCP (`chrome-devtools-plugin`)

The `chrome-devtools` MCP (`--autoConnect`) connects to your **main** Chrome profile via:
`~/Library/Application Support/Google/Chrome/DevToolsActivePort`

1. **Avoid the `--user-data-dir` trap:** Launching a separate instance (`open -n -a "Google Chrome" --args --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-debug`) creates a logged-out profile on port `9222`, while `--autoConnect` still reads your default Chrome profile folder.
2. **Enable remote debugging in your main Chrome window:**
   - Open `chrome://inspect/#remote-debugging`.
   - Check **Allow remote debugging for this browser instance**.
3. **Fix macOS `EPERM` on `DevToolsActivePort`:**
   - If `list_pages` fails with `EPERM: operation not permitted`, open **Apple menu -> System Settings -> Privacy & Security -> Full Disk Access**, add your host app (e.g., Antigravity or terminal), toggle it **ON**, and restart the app.
   - Run `list_pages` again to confirm your Chrome tabs appear.

---

## 2. Audit & Update Your Instagram Profile

1. Fill out `brand/app-brief.md` and `brand/voice.md` with your real product, audience, and tone.
2. Score your profile against `~/.gemini/config/skills/ig-profile/rubric.json` and save notes in `brand/profile-audit.md`.
3. Ensure your Instagram account is a **Professional account** (**Creator** or **Business**).
4. Update your **Bio** (150-char limit) on `https://www.instagram.com/accounts/edit/` and your **Name** field (30-char limit, `{Name} | {Keywords}`) in the Instagram mobile app or Accounts Centre.

---

## 3. Set Up Meta Developer App & Instagram Graph API

1. **Register as a Meta Developer:** Sign in at `https://developers.facebook.com/` and click **Get Started -> Developer -> Complete Registration**. (`/apps/` returns `Page Not Found` until registration is complete.)
2. **Create App:** Go to **All apps -> Create App** -> filter by **Content management** -> select **Manage messaging & content on Instagram**.
3. **Business Portfolio:** Under **Use cases -> Customize -> API setup with Unified login**, click **`+ Business portfolio`** to create/select a portfolio.
4. **Connect Instagram Account:** In **Meta Business Suite -> Settings -> Accounts -> Instagram accounts**, connect your Professional Instagram account. Copy the `selected_asset_id` (`178414...`) from the URL as your `IG_USER_ID`.
5. **Configure & Authorize Tester:**
   - Click **Create new configuration** under **1. Configure your app**.
   - Add your Instagram account as an **Instagram Tester** under **Roles -> Add people**.
   - Accept the invite on Instagram (`https://www.instagram.com/accounts/manage_access/` -> **Tester invitations -> Accept**).
6. **Generate Token:** Refresh **API setup with Unified login** and generate your token under **2. Generate access tokens** with `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`, and `instagram_manage_messages`.

---

## 4. Configure `.env` & Verify Auth

1. Copy `.env.example` to `.env` and lock permissions:
   ```bash
   cp .env.example .env
   chmod 600 .env
   ```
2. Set `IG_API_BASE`:
   - `https://graph.facebook.com/v21.0` for `EAA...` tokens (Unified / Facebook Login)
   - `https://graph.instagram.com/v21.0` for `IGAA...` tokens (Instagram Login)
3. Set `IG_USER_ID` and `IG_ACCESS_TOKEN`, then verify:
   ```bash
   python3 scripts/publish.py check-auth
   ```

---

## 5. Draft, Lint, Render & Publish

1. **Lint drafts** before queuing:
   ```bash
   python3 scripts/lint_post.py text content/carousels/<slug>.md --strict
   python3 scripts/lint_post.py caption content/captions/<slug>.txt --keywords "<k1>,<k2>" --strict
   ```
2. **Render carousel slides** (`1080x1350` PNG + JPEG):
   ```bash
   python3 scripts/render_carousel.py content/carousels/<slug>/deck.html
   ```
3. **Host `.jpg` / `.mp4` over public `https://`** (Meta Graph API requires JPEG for feed/carousel `image_url`, not PNG).
4. **Queue, approve, dry-run & publish:**
   ```bash
   python3 scripts/publish.py add --id <slug> --type CAROUSEL --media https://.../slide-01.jpg https://.../slide-02.jpg --caption-file content/captions/<slug>.txt
   python3 scripts/publish.py approve <slug>
   python3 scripts/publish.py run --id <slug> --dry-run
   python3 scripts/publish.py run --id <slug>
   ```
