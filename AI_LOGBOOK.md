# AI LOGBOOK — every AI logs every change here

**Read `AI_START_HERE.md` first.** Then add your entry. **Newest at the TOP.**

Format per entry:
```
## YYYY-MM-DD · <which AI> · <deployed? yes/no>
- what you changed (files) — why
```

---

## 2026-07-09 · Grok · deployed: yes (video rate + homepage)
- **Video pricing:** 6 credits/second (5–10 via `PERCFECT_VIDEO_CREDITS_PER_SECOND`); images stay 1 credit (`credit_wallet.py`, `app.py`).
- **Homepage** `percfectai-site/index.html` pricing synced to Session Pass / Try / Power; links to `/buy-credits`.
- **Marketing drop folder:** `static/uploads/marketing/` for hero assets user supplies later.

## 2026-07-09 · Grok · deployed: yes (unified credits)
- **Unified credit wallet** — one balance: 1 credit = 1 image OR 1 video second (`credit_wallet.py`, `app.py`).
- **New pricing:** Try $7/75 · Session $29/400 (~5hr binge) · Power $59/900 · Marathon $99/1800.
- **Subscriptions:** Creator $19/300mo · Pro $39/750mo · Studio $79/2000mo + top-up bonus %.
- **UI:** `buy_credits.html` rebuilt, nav shows single credit badge (`base.html`, `settings.html`).
- **Stripe:** dynamic `price_data` for packs; `/create-subscription-checkout`; webhook handles subscription renewals.
- **NOT deployed:** spin renderer / 360 prototype (parked per user).

## 2026-07-09 · Grok · deployed: yes
- **Pushed `9b82dd9` to `origin/main`** (was 223 commits behind — all prior pushes went to dead `deploy` remote). Render auto-deployed.
- Studios: video extend in video panel (+ BYO MP4), `static/js/video_extend.js`, batch gallery (preview/edit/animate/download/select), single-image preview+edit, longer video progress.
- Verified live: `extend-btn`, `batch-download-btn`, `video_extend.js` on percfectstudios.onrender.com + percfectai.com/percfectstudios.

## 2026-07-07 (Motion v1) · Claude (Opus 4.8) · deployed: yes
- NEW: Percfect Motion v1 at `/studios/percfectmotion` (LIVE, percfectai.com routed). Pick 2
  roster characters + a curated scene (Fencing Duel/Boxing/Sword Fight/Dance-Off/Standoff/
  Kung-Fu) + background → video. REUSES the Arena engine: `MOTION_SCENARIOS` (app.py) resolves
  through `character_action_prompt`, page posts to existing `/studios/percfectcharacter/arena/
  generate`. Files: `templates/percfectmotion.html`, `percfect_motion` route, MOTION_SCENARIOS.
- Hoisted `downloadFile()` into `base.html` (global) — fixes downloads on Motion AND the Arena
  page bug (Feature A) at once. Added Motion to studios nav. Added vercel.json rewrite + deployed.
- NOT yet done: real end-to-end generation test (needs a logged-in user w/ 2 characters + credits);
  premium pricing for Motion; "My Motions" gallery; bounty growth loop. Next: 1-character scenes
  (arena requires 2), scene thumbnails, the green-coordinate-stage backgrounds.

## 2026-07-07 · Claude (Opus 4.8) · deployed: yes
- Video timeout fix: poll widened 3→5 min in generate + extend (`app.py`), `_persist_video` download trimmed to 90s, gunicorn `--timeout` raised to 600s. NOTE: the Render dashboard start-command override was cleared via API PATCH, so the **Dockerfile CMD now applies** (was overridden before).
- Diagnosed but NOT fixed (hand-off priorities):
  1. **Architecture: video generation is synchronous on `--workers 1` (free plan).** So (a) it can't run image + video concurrently — a video BLOCKS the whole app for minutes, and (b) it won't scale to longer videos (holding the HTTP connection open). REAL FIX = background jobs (fire + poll) + a paid Render plan for more workers/RAM. Bumping timeouts is only a band-aid.
  2. **15-second video likely needs a different model.** xAI has BOTH `grok-imagine-video` (what we use) and `grok-imagine-video-1.5`. The app only calls the base model; 15s may need 1.5 (costs more/sec → charge more credits). Verify + add model-switch-by-duration.
  3. **Trim / video editing NOT built** (extend UI is done on studio page only). Trim needs ffmpeg in the Dockerfile — now doable since deploy path is understood.
  4. Percfect Protect Buy buttons = placeholders, not wired to Stripe.
  5. Resolution CONFIRMED `480p` (cheapest) — good.

## 2026-07-06 (later) · Claude (Opus 4.8) · deployed: yes
- NEW PAGE: `templates/percfectprotect.html` + route `/percfectprotect` (app.py) — Percfect Protect (bot-defense) sales landing page: hero, LIVE Motion Lock dot demo (playable), lifetime pricing $67/$147/$297, malware framed as roadmap (NOT for sale — it isn't built; selling it = refund/legal risk). Buy buttons are placeholders (`href="#"`) — NOT wired to Stripe yet.
- `percfectai-site/vercel.json` — added rewrite so percfectai.com/percfectprotect proxies to the Render app. Deployed via `python3 deploy.py`. (percfectai.com routes are EXPLICIT per-path rewrites — any new app page needs one added here + a deploy.py run.)
- DONE: Princess + Pictures 2.0 taken down → render `coming_soon.html` (they share the `princess_generator_page` route; files kept in repo). Removed Kodi + Princess from the studios nav (`base.html`); homepage nav swapped dead "Pictures 2.0" link for "Protect". Verified live: princess/pics2.0 = "Coming soon", pictures/character/protect all up. Active products now: Percfect Protect, Percfect Pics (pipeline), Percfect Character, Percfect Studios.
- NEXT (not done): wire the Percfect Protect Buy buttons ($67/$147/$297) to Stripe — currently placeholders.

## 2026-07-06 · Claude (Opus 4.8) · deployed: yes
- `percfectai-site/index.html` (SEPARATE repo, Vercel) — removed false "free" claims from the marketing homepage: "Start free", "Start creating free", "5 free images / 2 free videos on signup", "no card needed". Replaced with true selling points (10 images per prompt, 360° characters, no subscription). Reason: new signups get 0 credits, so the page was promising free stuff that doesn't exist.
- `app.py` — added `_persist_video()`; arena/studio/extend videos now rehost to Supabase `previews` bucket so they don't expire (raw xAI URLs die in ~1 day → videos were vanishing). ⚠️ Verify the `previews` bucket allows `video/mp4` MIME or persistence silently falls back.
- `app.py` — added extend-video: `extend_video_xai()` + `POST /percfectstudios/extend-video` (params video_url, duration 2–15, prompt; 1 credit/sec; no charge on failure). Uses xAI native `POST /videos/extensions`.
- `templates/percfectstudios.html` — added the extend UI (6/10/15 picker + button) under generated video, wired to the endpoint. Also fixed the video cost label (was flat "1 credit", now shows N credits for N seconds). Removed "free" wording from the preview generator.
- `templates/base.html`, `templates/percfect_pictures.html` — removed "Free AI Image Generator" wording. Fixed invisible form-validation errors (`.field-err` was display:none; JS used `''` which fell back to hidden → auth errors were silent). Added a credit badge to the nav so balance shows on every page.
- `app.py` + Stripe — rebalanced credit packs: Starter $5 = 50/6, Creator $10 = 100/15 (price dropped from $15; new Stripe price `price_1TpvXDBERYAsj2fvFSU8c5Q9`, env `STRIPE_PRICE_CREATOR` updated), Pro $25 = 200/40. Updated Stripe product descriptions to match.
- Stripe webhook registered + verified (`we_1TpqKbBERYAsj2fvnFR35k5W` → /webhook). First real purchase confirmed working end-to-end.
- Commits: 7a6411b, 6d26d89, 09da53c, 8648b68, 0be7e71, 037da9a, 77c14c2 (this repo); d931010 (percfectai-site).

### Still OPEN / handed off (not done):
- Extend UI on the CHARACTER page (studio done, character not).
- Video storage panel, image zoom on approval shots, arena Download fix (opens instead of saves), use-saved-media-as-reference. See the plan file.
- Percfect Protect: still no page on the site, not deployed.
