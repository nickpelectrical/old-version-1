# ⚠️ EVERY AI: READ THIS ENTIRE FILE BEFORE TOUCHING ANYTHING. THEN LOG YOUR WORK IN `AI_LOGBOOK.md`.

Multiple AIs (Claude, Grok, others) work on Nick's project. That has caused broken confusion, duplicated features, and downtime. These rules exist to stop it. **No exceptions.**

## 🚫 NO VERCEL. NOT ANYMORE. (Nick, 2026-09-18)
Vercel is gone. **All of percfectai.com, the homepage `/` included, is THIS repo on Render**, with Cloudflare in front (checked 2026-09-18: `/` and `/homebase` both answer with `x-render-origin-server: gunicorn`). The only deploy is `git push origin main`. Ignore every Vercel, `deploy.py`, `vercel.json` or `~/percfectai-site` instruction in older handoff docs; they're stale.

## THE RULES
1. **Read this whole file first.** Then skim `AI_LOGBOOK.md` to see what was already done and by whom.
2. **Log EVERY change** you make in `AI_LOGBOOK.md` — newest entry at the top. Date, which AI, what you changed, which files, and whether you deployed. If it's not logged, it didn't happen.
3. **Stay in your lane.** Only edit the product/files you were assigned. Do NOT touch another AI's area (see ownership map). If you must edit a SHARED file (`base.html`, `app.py`), log it loudly and assume someone else may be in it.
4. **Deploying restarts the LIVE app.** A `git push origin main` triggers a Render auto-deploy that restarts the whole app for ~30–60s — every page blips. Batch your changes into ONE push. Don't push 6 times in a row.
5. **NEVER paste secrets** (API keys, tokens) into chat — they get logged. Keys live in `/Users/nickperc/claude/keys.txt` and a gitignored copy at **`HANDOFFS/keys.txt`**. Never commit keys to a repo (both paths are in `.gitignore`).
6. **Don't guess where something lives — check the map below.** Everything on percfectai.com, homepage included, is in this repo. Editing the wrong repo wastes everyone's time and money.

## THE ECOSYSTEM MAP (what lives where)
| Thing | Repo / location | Host | Notes |
|---|---|---|---|
| **PercfectStudios app** (image/video/character/arena/buy-credits) | THIS repo `~/percfectstudios` | Render (auto-deploys `origin/main`) | Flask. Live at percfectai.com (Cloudflare → Render) + percfectstudios.onrender.com |
| **Percfect Productions** (clip stitcher) | THIS repo `static/percfectproductions/` · `/percfectproductions` | Render | Client SPA. Fingerprint / group / stitch / export. No Vercel. |
| **Homepage** (`/`, the landing page) | THIS repo | Render | Served by this Flask app. **No Vercel.** `~/percfectai-site` is retired. |
| **Picture Percfect** (watermark/upscale/split) | in THIS repo, `/studios/picturepercfect` | Render | Distinct product, same app |
| **Percfect Protect** (bot defense) | `~/PercfectShield` | NOT deployed yet | Standalone Flask; has a business plan + logo (typo'd "PERCPECT") |
| **Kodi / Fire Stick app** ("Cody") | THIS repo (`kodi/`, `kodi-dist/`; routes `/kodi`, `/k`, `/repository.zip`) | Render | Grok/other handles it — leave alone unless assigned |

## DEPLOY FACTS
- This app: remote `origin` = `github.com/nickpelectrical/percfectstudios`. `deploy` remote (herecumsyagirl) is NOT pushable — ignore it. Render service `srv-d8tpb5n7f7vs73fdvur0`, autoDeploy ON.
- **No Vercel.** Vercel, `~/percfectai-site` and its `deploy.py` are retired. Homepage changes go in this repo and ship with the same `git push origin main`.
- **Push = live restart.** Verify after: `curl -s -o /dev/null -w "%{http_code}" https://percfectai.com/`.

## PRICING / PRODUCT TRUTH (as of 2026-07-09)
- **One wallet:** 1 credit = 1 image · **6 credits = 1 second of video** (env: `PERCFECT_VIDEO_CREDITS_PER_SECOND`, range 5–10).
- **One-time passes:** Try $7/75 · Session $29/400 (~5-hour binge) · Power $59/900 · Marathon $99/1800.
- **Subscriptions:** Creator $19/mo/300 · Pro $39/mo/750 · Studio $79/mo/2000 (+ top-up bonus %).
- **Nothing is free.** New signups get 0 credits. Do not write "free" anywhere unless it's literally true (coupon codes give free credits; that's it).
- Coupons: private only (never list on site). Ladder: 25 / 50 / 75 / 60 wallet credits. Unified wallet — not “images + video time.”

## WHERE THE DETAIL IS
- Full feature plan: `/Users/nickperc/.claude/plans/serene-foraging-wirth.md`
- Character section deep-dive: `/Users/nickperc/CHARACTER_SECTION_HANDOFF.md`
- Change history: `AI_LOGBOOK.md` (right next to this file)

## AGENT REPORTS (for Grok Build)
When Vanessa/Mira/Sal fail or hand off: see `GROK_AGENT_REPORTS.md` in this repo.
