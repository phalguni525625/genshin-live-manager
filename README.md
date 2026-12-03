# Genshin Live Manager

A local, beginner-friendly desktop application to stream **Genshin Impact** to YouTube
with OBS Studio, a one-click launcher, Telegram approvals, and post-stream reports.
Everything runs locally on this Dell Precision PC. No cloud, no paid services.

> **Status:** Phases 0–7 complete; Phase 8 (packaging) complete; Phase 9 in progress.
> All 39 automated tests pass.

---

## What it does
- One-click **Genshin Live** launcher opens a local dashboard at http://127.0.0.1:8000/.
- Prepares an OBS scene + a YouTube broadcast, then **waits for your explicit approval**
  (dashboard or Telegram) before ever going live.
- Records locally (MKV → MP4 via FFmpeg) and produces a post-stream report with whatever
  analytics the official YouTube APIs actually provide.
- Shows your UPI donation QR and Telegram username in the gameplay overlay
  (placeholders until you supply the real assets).

## Requirements (already satisfied on this PC)
| Component | Version |
|---|---|
| Windows 10 Pro | 22H2 (build 19045) |
| CPU / RAM | Intel i5-6500T, 16 GB DDR4 |
| GPU | Intel HD 530 (Quick Sync hardware encoder) |
| Python | 3.12.10 (`.venv`) |
| OBS Studio | 33.0.3 |
| FFmpeg | 9.1 |
| Git / Node.js | 2.55 / 26.7 |
| Docker | optional (daemon not running; local Python is used) |

## Setup (first run)
```
scripts\setup.bat
```
Creates the virtualenv, installs dependencies, prepares `.env`, generates placeholder
assets + OBS scene collection, initializes the SQLite database, and runs the tests.

## Run
Double-click **Genshin Live** on the Desktop, or run:
```
scripts\start.bat
```

## Configuration (all local, never commit `.env`)
Copy `.env.example` → `.env` and fill in:
- `OBS_WS_PASSWORD` — OBS → Tools → WebSocket Server Settings.
- `config/client_secret.json` — Google Cloud Console OAuth client (see below).
- `TELEGRAM_BOT_TOKEN` + `TELEGRAM_ALLOWED_USER_ID` — optional; blank = local-only mode.
- `UPI_QR_IMAGE` / `UPI_PAYMENT_URI` and `TELEGRAM_USERNAME` — your real assets.

### Google / YouTube OAuth setup
1. Go to https://console.cloud.google.com/ → create a project.
2. Enable **YouTube Data API v3** and **YouTube Analytics API**.
3. Create an OAuth consent screen (External, add your Google account as a test user).
4. Credentials → Create OAuth client ID → **Desktop app** → download JSON.
5. Save it as `config/client_secret.json`.
6. First `/prepare` triggers a browser OAuth flow; the token is stored in `config/token.json`
   (excluded from Git).

### Telegram bot setup
1. Talk to https://t.me/BotFather → `/newbot` → copy the token.
2. Get your numeric user ID (e.g. from @userinfobot).
3. Put both in `.env`. Privileged commands require your numeric ID (usernames are not trusted).

### OBS setup
1. Install OBS (already done). Open it once to create default config.
2. Tools → WebSocket Server Settings → enable, set a strong password, copy to `.env`.
3. Scene Collection → Import → `assets/scenes/genshin_live_scene_collection.json`.
4. Settings → Video: 1280×720 canvas + output, 30 FPS.
5. Settings → Output → Encoder: **Intel Quick Sync H.264** (or x264 if QSV misbehaves).
6. Settings → Output → Recording: MKV, path = `data/recordings`.

## One-click stream flow
1. Click **Genshin Live**.
2. In the dashboard, click **Prepare** (or use `/prepare` in Telegram).
3. Review the preview (title, privacy, broadcast ID).
4. Approve the exact pending action (dashboard `/approve` or Telegram `/approve ID`).
5. The app sets the Gameplay scene, starts local recording, then starts streaming.
6. Telegram alerts you on failures/reconnects.
7. Stop via the confirmation workflow (public stream ends; local recording is kept).
8. View the post-stream report at `/api/report/{id}`.

## Security
- API binds to `127.0.0.1` only; no ports exposed publicly.
- Secrets are redacted from logs; `.env`, tokens, DB, and recordings are excluded from Git.
- No public broadcast starts without an explicit, non-expired approval tied to the exact
  prepared broadcast. Stale approvals expire; changed details require fresh approval.
- Donation panel stays disabled until you supply and verify a real UPI QR + Telegram username.

## Testing
```
.venv\Scripts\python.exe -m pytest tests\ -q
```
Covers config, DB persistence, approval expiry/identity, duplicate-broadcast prevention,
OBS auth, Telegram authorization, YouTube error handling (mocked), recording dir checks,
start/stop approval flows, secret redaction, and analytics reporting. No real public
livestreams are created during tests.

## Progress checklist
- [x] Phase 0 — Inspect PC
- [x] Phase 1 — Foundation (structure, config, DB, logging, dashboard, tests)
- [x] Phase 2 — OBS scenes + WebSocket client
- [x] Phase 3 — Overlay placeholders + editable branding
- [x] Phase 4 — YouTube OAuth + broadcast prep (idempotent)
- [x] Phase 5 — Approval workflow + one-click flow
- [x] Phase 6 — Telegram bot (identity-checked)
- [x] Phase 7 — Analytics + post-stream report
- [x] Phase 8 — Docker files, desktop shortcut, docs
- [ ] Phase 9 — Final verification (in progress)

## Awaiting your configuration
- Real UPI QR image + payment URI (donation panel stays disabled until then).
- Your Telegram username for the overlay.
- Google OAuth `client_secret.json`.
- Telegram bot token + your numeric user ID.
- OBS WebSocket password.

The app is fully usable in local-only mode with clearly marked placeholders until these are provided.