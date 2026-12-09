# Setup Guide — Instagram Manager

## 1. Prerequisites

- **OS:** macOS (default Chrome path `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` in `scripts/render_carousel.py`).
- **Python:** Python 3.10+ with Pillow (`pip install pillow`).
- **Skills:** Global `ig-*` skills in `~/.gemini/config/skills/` (`ig-profile`, `ig-plan`, `ig-viral`, `ig-reel`, `ig-carousel`, `ig-caption`, `ig-story`, `ig-human`, `ig-comment`, `ig-reply`, `ig-dm`, `ig-repurpose`, `ig-audit`) and local skills in `.agents/skills/`.
- **Instagram Account:** Switched to a **Professional account** (**Creator** or **Business**) under **Settings -> Account type and tools**.

---

## 2. Configure `.env` Safely

```bash
cp .env.example .env
chmod 600 .env
```

Keep `.env` out of Git (already listed in `.gitignore`).

---

## 3. Meta Developer App & Graph API Token

1. Register at `https://developers.facebook.com/` (**Get Started -> Developer -> Complete Registration**).
2. Go to **My Apps -> Create App** -> **Content management -> Manage messaging & content on Instagram** (or **Other -> Business**).
3. Under **Use cases -> Customize -> API setup with Unified login**, click **`+ Business portfolio`** to link or create a Business Portfolio.
4. In **Meta Business Suite -> Settings -> Accounts -> Instagram accounts**, connect your Instagram Professional account. Note `selected_asset_id` in the URL (`178414...`) — this is `IG_USER_ID`.
5. Under **1. Configure your app**, click **Create new configuration**.
6. Under **App roles -> Roles -> Add people**, add your account as an **Instagram Tester**, then accept the invite in Instagram (**Settings -> Website permissions -> Apps and websites -> Tester invitations**).
7. Under **2. Generate access tokens**, generate a token with `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`, and `instagram_manage_messages`.
8. Fill `.env` and verify:
   - Use `IG_API_BASE=https://graph.facebook.com/v21.0` for Unified/Facebook Login tokens (`EAA...`).
   - Use `IG_API_BASE=https://graph.instagram.com/v21.0` for Instagram Login tokens (`IGAA...`).
   ```bash
   python3 scripts/publish.py check-auth
   ```

---

## 4. Chrome DevTools MCP (Optional Browser Inspection)

1. Open `chrome://inspect/#remote-debugging` in your main Chrome window and check **Allow remote debugging for this browser instance**.
2. On macOS, grant your host app/IDE **System Settings -> Privacy & Security -> Full Disk Access** so `chrome-devtools` MCP (`--autoConnect`) can read `~/Library/Application Support/Google/Chrome/DevToolsActivePort`.
3. Verify with `list_pages`.

---

## 5. Content & Publishing Workflow

1. Fill in `brand/app-brief.md` and `brand/voice.md` for your business or product.
2. Lint drafts with `scripts/lint_post.py --strict`.
3. Render HTML carousels (`1080x1350` PNG + JPEG) with `scripts/render_carousel.py`.
4. Host `.jpg` / `.mp4` assets on a public `https://` URL (Cloudflare R2, S3, Vercel Blob, or public repo raw URLs). Note: Meta's feed/carousel `image_url` requires **JPEG** (`.jpg`), not `.png`.
5. Run `scripts/publish.py add` -> `approve` -> `run --dry-run` -> `run`.
6. Run `python3 -m unittest discover -s tests -v`.
