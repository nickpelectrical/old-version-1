# SESSION HANDOFF — 2026-07-12 (Grok / Nick)

**Read first:** `AI_START_HERE.md` → permanent MAP in `AI_LOGBOOK.md` (top) → this file → then code.

**Nick’s standing orders:** one thing at a time; **do not mix API keys**; original keys = image/video only; person-named keys = chat/voice only; stop thrashing UI when asked to leave it alone.

---

## 1. What this session was about

Nick wanted:

1. **Vanessa** as admin personal assistant (voice STT + spoken replies) — not public.
2. **Key silos** enforced: chat ≠ voice ≠ image. Never put a voice key on image gen.
3. **Photos** UX: Characters-style 📸 refs, click filled pic → drop `📸`+`1️⃣` into prompt; backend maps to `<IMAGE_N>`; batch of 10 faster via multi-key parallel.
4. Stop fake credits / wrong key mixing / dual TTS.

**Latest hard truth (verified live):** photo **generation works** on production with 15 image keys. Key-silo work was about *not mixing* keys — not “use voice keys for images.”

---

## 2. Dual-host map (do not edit the wrong repo)

| Surface | Path | Host | Deploy |
|--------|------|------|--------|
| Studio (photos/videos/characters/arena/Vanessa/credits) | `~/percfectstudios` | **Render** | `git push origin main` (auto-deploy ~30–60s restart) |
| Marketing homepage | `~/percfectai-site` | **Vercel** | `python3 deploy.py` — **not** git push alone |
| Live site | percfectai.com | Vercel front + studio proxied to Render | |

Git remotes for Studio:

- **`origin`** = `github.com/nickpelectrical/percfectstudios` ← **this is what Render deploys**
- `kodi-firestick` = other remote; local `main` sometimes tracks it — always push **`origin main`**

---

## 3. xAI key silos — NEVER MIX

| Silo | Env (Render) | Used for | Code |
|------|----------------|----------|------|
| **IMAGE / VIDEO** | `XAI_API_KEYS` (comma pool) | Imagine photo/video, batch | `xai_keys.py` → `load_xai_keys` / `next_key` |
| **Vanessa chat** | `XAI_VANESSA_API_KEY` | Support Vanessa text only | `app._support_agent_key("vanessa")` |
| **Mira chat** | `XAI_MIRA_API_KEY` | Mira text only | `_support_agent_key("mira")` |
| **Sal chat** | `XAI_SAL_API_KEY` or `XAI_DEBUG_SUPPORT_API_KEY` | Debug agent Sal | `_support_agent_key("sal"/"debug")` |
| **Ashley chat** | `XAI_ASHLEY_API_KEY` or `XAI_USER_SUPPORT_API_KEY` | User support | `_support_agent_key("ashley"/"user")` |
| **Voice TTS** | `XAI_TTS_API_KEY` | Ara/Eve speech only | `_support_agent_key("tts")` → `/studios/support/tts` |

**Rules:**

1. Do **not** put person/TTS keys in `XAI_API_KEYS`.
2. Do **not** use voice/chat keys for image or video.
3. Do **not** use image pool for chat or TTS.
4. No cross-person fallthrough (Vanessa does not borrow Mira’s key).
5. Image pool round-robins; batch/single image pass **explicit** `api_key=next_key()` (ContextVar alone is unsafe in thread pools).

Live check (no auth):  
`GET https://percfectstudios.onrender.com/percfectstudios/task-handlers`  
→ expect `key_count` ≈ 15, handlers include `image` and `batch`.

Local `.env` often has image pool + Sal/Ashley but **may lack** `XAI_VANESSA_API_KEY` / `XAI_MIRA_API_KEY` / `XAI_TTS_API_KEY` — those must be set on **Render** for voice/chat.

---

## 4. Photo generation — current architecture

### Product UI (real path)

- URL: `/percfectstudios/photos` (also `/studio/photos`, `/studios/percfectphotos`; aliases `/studios/photos` if present)
- Template: **`templates/percfectstudios.html`** with `studio_mode="photos"`  
  **Not** `photos_live.html` (that is mock / design-only at `/percfectstudios/photos-mock`)

### Flow

1. Browser `POST` FormData → `/percfectstudios/generate-image` or `/generate-batch`
2. Server builds prompt (`_normalize_image_ref_tags`: `📸1️⃣` → `<IMAGE_1>`), rehosts refs, enqueues job
3. Client polls `/percfectstudios/generation-job/<id>` via `static/js/studio_jobs.js` (`PercfectStudioJobs`)
4. Worker runs `studio_task_handlers` `image` / `batch` → `generate_image_xai` → persist to Supabase `previews` → return public URL

### Important files

| File | Role |
|------|------|
| `xai_keys.py` | Image/video key pool only |
| `app.py` | Routes, `generate_image_xai`, `_support_agent_key`, `_normalize_image_ref_tags`, `_rehost_refs_for_job` |
| `studio_task_handlers.py` | `handle_image`, `handle_batch` (multi-key parallel) |
| `studio_jobs.py` / `studio_enqueue.py` | Async jobs |
| `static/js/studio_jobs.js` | Poll/flatten results (batch deadline ~5 min) |
| `templates/percfectstudios.html` | Photos UI, refs 📸, generate/batch buttons |

### Recent gen harden (commits around `c953aee` / follow-ups)

- Rehost `data:` ref uploads to public URLs **before** job enqueue (avoids huge JSON payload flakes)
- Single image: explicit `api_key=next_key()` like batch
- Edit API: try object + `image_url` payload shapes
- Cache-bust `studio_jobs.js` on product page when needed

### Live smoke (2026-07-12, support test user)

| Action | Result |
|--------|--------|
| Single generate | done + public URL ~10s |
| Batch of 10 | done + 10 URLs |
| Ref + 📸 emoji | done |
| 3 refs | done |
| `key_count` | **15** |

If Nick says “still broken,” ask for **exact error string / screenshot** — backend was returning images; failures may be session, credits, content filter, or a specific UI path.

---

## 5. Vanessa / voice / support agents

| Piece | Notes |
|-------|--------|
| Admin-only | Non-admins should not get Vanessa/Mira UI/API |
| Chat | Own env keys only (see silos) |
| TTS | `XAI_TTS_API_KEY` only → `/studios/support/tts` (Ara/Eve) — **not** browser dual-TTS if cloud works |
| STT | Browser SpeechRecognition; mic must start on user gesture (no async getUserMedia *before* `rec.start()`) |
| Assets | `static/js/vanessa_voice.js`, `vanessa_popup.js`, `vanessa_popup.css/html`, avatar under `static/assets/companions/` |
| FAB | Vanessa bottom-left so library 📚 can stay bottom-right |

**Render env must set** person keys + TTS if chat/voice is expected to work. Local may not have them.

---

## 6. Credits / product truth

- Wallet: real `picture_credits` / `video_credits` (no fake 240)
- ~1 credit per image; refs add cost (`photo_generate_cost`); video multi-credit/sec via env
- Nothing free by default; coupons only when real

---

## 7. Deploy checklist

**Studio (this repo):**

```bash
cd ~/percfectstudios
git push origin main   # Render auto-deploy
# verify:
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers
```

**Homepage (`~/percfectai-site`):**

```bash
cd ~/percfectai-site
python3 deploy.py      # required; git push alone does NOT ship Vercel
```

**After every change:** log in `AI_LOGBOOK.md` (newest at top). If it’s not logged, it didn’t happen.

---

## 8. What is NOT finished / open risks

| Item | Status |
|------|--------|
| Photo gen backend | **Working live** (verified); hardened and pushed |
| Key silos in code | **In place** — Nick must keep Render env correct |
| Vanessa/Mira/TTS on Render | Confirm envs set; local often missing person keys |
| Sal reliability | Earlier session work; re-check if Nick complains |
| Homepage studio cards / Vercel | Only if Nick reopens; needs `deploy.py` |
| Uncommitted local noise | Many unrelated dirty files (telegram bot, previews, scripts) — **don’t** bulk-commit without ask |
| Intermittent ref error once | Saw `cannot access local variable 'response'` once under load; later refs succeeded; rehost may have addressed payload flakes — watch logs if it returns |

---

## 9. Do / don’t for the next agent

**Do**

- Read MAP + logbook first
- Touch **one** product slice Nick asked for
- Keep keys siloed
- Smoke live after deploy (`task-handlers` + one real generate if possible)
- Log in `AI_LOGBOOK.md`

**Don’t**

- Mix voice/chat keys into `XAI_API_KEYS` or image gen
- “Fix” generation by borrowing speech keys
- Thrash Vanessa/UI while fixing photos (or vice versa) unless asked
- Deploy homepage with only `git push`
- Commit secrets or paste full API keys into chat/logs
- Assume `photos_live.html` is production

---

## 10. Quick commands (next agent)

```bash
# Live key count
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers | python3 -m json.tool

# Login + one image (test user from scripts/test_all_handlers_live.py defaults)
# POST /auth/login then POST /percfectstudios/generate-image then poll generation-job
```

Useful test script: `scripts/test_all_handlers_live.py` (uses env `PERCFECT_TEST_USER` / `PERCFECT_TEST_PASSWORD` or baked defaults — **do not** print passwords into logbook).

---

## 11. Recent commits (origin/main tip area)

- `859fe52` — Alias `/studios/photos|videos`, bust `studio_jobs` cache  
- `c953aee` — Harden photo gen (ref rehost, explicit keys, edit fallbacks)  
- `cf282de` — Person-named keys only, no cross-person fallthrough  
- `6a32966` / `ebf44e6` — Hard separate chat / voice / image  

---

## 12. Nick-facing one-liner

**Photo generator is live and verified (15 image keys). Chat/voice use separate person-named keys. Map lives at the top of `AI_LOGBOOK.md`. Next agent: do not mix keys; log everything; push only `origin main` for Studio.**

---

*Written 2026-07-12 for handoff between agents / sessions. Update this file or logbook when facts change.*
