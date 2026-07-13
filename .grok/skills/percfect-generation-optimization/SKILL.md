---
name: percfect-generation-optimization
description: >
  Make Percfect Studio generation as fast as possible: Photos, Videos, Arena,
  360 spin, characters, batch, motion BG fill — keys, task handlers, fail-fast,
  GO scale (GO-0…GO-5), parallel slots, video poll, persist, job-poll correctness.
  Use when Nick says optimize generation, speed up gens, GO scale, generation
  optimization, fastest possible, or runs /percfect-generation-optimization.
  Always load percfect-xai-key-silos first. Not UI redesign. Deploy only with Nick yes.
---

# Percfect Generation Optimization

**Mission:** Shortest time from user click → result URL (or clear fail), on every surface that uses xAI.

**Always load with:** `percfect-xai-key-silos`  
**Often with:** `percfect-backend`, `percfect-studio-photos`  
**Handoff:** `HANDOFFS/06_BACKEND.md` (GO scale lives there too)  
**Secrets for ops:** `HANDOFFS/keys.txt` (gitignored; copy of `~/claude/keys.txt`) → `RENDER_API_KEY`, `RENDER_SERVICE_ID` (Render logs / deploys)

You own **speed of gen paths**. You do **not** redesign UI or mix API key silos.

---

## GO scale (required — score every speed change)

| Level | Name | Requirement | Target (queue empty) |
|-------|------|-------------|----------------------|
| **GO-0** | Broken / baseline | Works but slow, double-burn keys, stacked timeouts, failed jobs hang UI | Fix immediately |
| **GO-1** | Fail-fast image | No 75s+quality ladder; tight timeouts; content filter aborts; **timeout raises (no 2nd shape wait)** | One photo **≤20s** wall; hard fail **≤45s** |
| **GO-2** | Key-parallel | Single-shot uses `_job_media_key`; batch/threads use `_fresh_media_key` / `next_key` | Batch 10 ≈ one wave |
| **GO-3** | Video snappy poll | Adaptive poll 0→1s→2s→3s; same key submit+poll | Detect done **≤3s** after xAI finishes |
| **GO-4** | Multi-step parallel | Character extras / independent shots parallel across keys | Pack angles not fully sequential |
| **GO-5** | Ops + all surfaces | Timing logs; every xAI handler on GO-1–4; durable job store; poll returns failed as 200 | Motion BG fill, extend, arena, spin included |

**Rule:** Do not claim “optimized” unless the touched surface meets the matching GO level.  
**Motion extract/retarget** stay GO-N/A (no xAI). **`motion_save_background` fill** must meet **GO-1 + GO-2** (same as Photos).

Also documented in: `HANDOFFS/06_BACKEND.md` → section **Generation Optimization (GO scale)**.

---

## Live facts (verify before “still slow” work)

| Check | How | Healthy |
|-------|-----|---------|
| Deploy commit | Render deploys API or dashboard | Latest `main` (fail-fast = `e96de9f` Image gen: real fail-fast…) |
| Handlers + keys | `GET /percfectstudios/task-handlers` | `handler_count` 23, `key_count` 15, `jobs_live.active` 0 when idle |
| Render logs | API `https://api.render.com/v1/logs?ownerId=…&resource=srv-…` using keys from `~/claude/keys.txt` | No stacked timeouts; content-mod fails in seconds |
| Job poll | `GET /percfectstudios/generation-job/<id>` (session cookie) | **200** for pending/processing/done/**failed**; **404 only** if job truly missing |
| Queue backend | App log line | Prefer Postgres `generation_jobs`; **not** “table missing — falling back to storage queue” |

**Render service:** `srv-d8tpb5n7f7vs73fdvur0` (free plan, 1 instance, gthread workers=1 threads=24).

---

## Key silos (non-negotiable)

| Pool | Env | Used for gen? |
|------|-----|----------------|
| IMAGE / VIDEO | `XAI_API_KEYS` (15) | **Yes** — all photos, video, arena, spin, characters |
| Chat agents | Vanessa / Mira / Sal / Ashley envs | **Never** for image/video |
| TTS / voice agents | `XAI_TTS_*` / other-account voice keys | **Never** for image/video |

Wrong keys = failures or slow retries, not “more power.”

---

## Surfaces → handlers → speed levers (full map)

| Surface | Job kind | xAI? | Speed levers |
|---------|----------|------|--------------|
| Photos single | `image` | yes | `_job_media_key`, fail-fast image, fast persist |
| Photos batch | `batch` | yes | Parallel min(N, keys); each `_fresh_media_key` / `next_key` |
| Videos | `video` | yes | Adaptive video poll; `_job_media_key` |
| **Extend** | `extend` | yes | Same as video (`extend_video_xai` + adaptive poll) |
| Arena / fight | `arena`, `fight` | yes | Video path + public frame URL |
| Character 360 | `spin` | yes | Adaptive poll; soft retry **only** on moderation |
| Characters gen | `character_one` | yes | `_job_media_key` on all image calls |
| Characters pack | `character_finalize` | yes | Parallel poses with `_fresh_media_key` each |
| Characters refine/restyle | `character_refine`, `character_restyle` | yes | Job key + parallel fresh keys for extras |
| Split card + spin | `character_split_version` | yes | Video spin with job key |
| Motion fill BG | `motion_save_background` | yes | Image fill with `_job_media_key` |
| Motion extract/retarget | `motion_build_*`, `motion_retarget` | **no** | Local MediaPipe — no xAI key path |
| Motion adjust | `character_adjust` | **no** | DB-only |
| Trading card | `trading_card` | yes | Same as single image |
| Princess / logo | `princess_image`, `picture_logo` | yes | `_job_media_key` |
| API image | `api_image` | fal | fal.ai (not XAI_API_KEYS) |
| API video | `api_video` | yes | Same as studio video |

**Helpers in handlers:** `_job_media_key()` (single-shot), `_fresh_media_key()` (thread-pool).  
Handlers: `studio_task_handlers.py`. Jobs: `studio_jobs.py` + `studio_enqueue.py`.

---

## Speed rules (do these)

### 1. Keys + handlers

1. Job runner: `use_key(next_key())` **once** per job.
2. Single-shot handlers (`image`, `trading_card`, video helpers): **`api_key=get_api_key()`** via `_job_media_key` — never a second `next_key()` (double-burn skips keys and wastes RR).
3. Thread-pool batch: each worker **`next_key()`** (ContextVar does not cross threads).
4. Cap concurrent jobs ≈ `len(XAI_API_KEYS)` via `max_concurrent_jobs()`.

### 2. Image path (`generate_image_xai`) — **GO-1 live defaults (e96de9f+)**

1. Default model: `grok-imagine-image` only.
2. Quality model **only** if `XAI_IMAGE_MODEL_QUALITY` is set — never auto-chain after timeout.
3. **Timeouts (hard caps, one shot):**
   - Text-only: **35s** (next model 25s if model truly unavailable)
   - With refs/edits: **45s** (next model 30s)
   - Multi-`n` text-only: **55s**
4. **Timeout → `raise` immediately** — do **not** try the next payload shape for another full wait (that was stacking past 1 minute).
5. Content filter / hard error → **raise immediately** (no second full wait).
6. Log timings: `xai=…s persist=…s` on `handle_image` / motion fill.

### 3. Video path (`generate_video_xai` / extend / spin / arena)

1. One Bearer key for submit **and** all polls.
2. Adaptive poll: **1s** first ~20s, **2s** until ~90s, then **3s** (not fixed 5s forever).
3. Fail fast on moderation / failed status.
4. Ensure start frame is **public HTTPS** (`_public_image_url_for_xai`) before submit.
5. Shared helper: `_poll_xai_video_job` — use it for video + extend so all pages get the same speed.

### 4. Queue / workers

1. Web default: when Postgres jobs table is missing, code falls back to **storage queue** + inline threads. Prefer real table.
2. **Must run migration:** `migrations/20260710_generation_jobs.sql` on Supabase so `generation_jobs` exists. Log warning  
   `generation_jobs table missing — falling back to storage queue` = **slower polls** (multiple Storage downloads per status) and weaker durability across deploys.
3. If `STUDIO_QUEUE_BACKEND=postgres` and inline off, worker process **must** be alive or gens sit forever.
4. Browser poll: images **400ms**, video kinds **800ms** (`static/js/studio_jobs.js`).
5. **Failed job HTTP status:** poll routes must return **200 + `status: failed` + `error`**. Never treat `error` text alone as 404 — that made Characters spin “Starting…” for minutes after a 3s content-mod fail.

### 5. Persist / rehost

1. Rehost data-URI refs **before** enqueue (small payload). Enqueue-only POST still ~3–5s on free tier when rehosting refs — watch logs `responseTimeMS` on `generate-image` / `generate-one`.
2. Persist result once; download timeout tight (~25s), not 60s default hang.
3. Skip re-upload if URL already on Supabase public storage.

### 6. Hosting / deploy (biggest non-code slowdowns)

| Factor | Effect | Mitigation |
|--------|--------|------------|
| **Render free plan** | Single instance; cold starts; deploys kill in-flight threads | Paid instance when Nick ok; avoid thrash deploys |
| **workers=1 gthread** | One process; heavy gens share threads with HTTP polls | OK for free; poll is cheap; don’t block event loop with sync xAI on request thread (jobs already background threads) |
| **Deploy mid-gen** | Job thread dies; storage job may 404 forever | Durable Postgres jobs + fewer deploys |
| **Content moderation** | xAI returns 400 in ~seconds; user sees fail (or hang if poll bug) | Fail-fast raise + correct 200 failed poll |

---

## Anti-patterns (never)

- 75s timeout → try quality model another 60s (1–3 min one photo)
- Timeout on shape A → try shape B with another full timeout (fixed in e96de9f)
- `next_key()` in job runner **and** handler for the same single image
- Chat/TTS keys in `XAI_API_KEYS`
- Fixed `sleep(5)` video poll for 96 iterations when job finished long ago
- **`if data.get("error"): return 404`** on job poll (failed jobs always have `error` text)
- Browser treating every 404 as “still starting” for the full deadline without reading failed body
- Five deploys thrashing Render while “optimizing”
- Pasting full API keys into chat or logbook

---

## Code anchors

| What | Where |
|------|--------|
| Image gen fail-fast | `app.py` → `generate_image_xai` (35s/45s/55s, raise on timeout) |
| Session job poll | `app.py` → `studio_generation_job` (200 for failed) |
| API job poll | `app.py` → `api_generation_job` |
| Video gen + poll | `app.py` → `generate_video_xai`, `extend_video_xai`, `_poll_xai_video_job` |
| Keys | `xai_keys.py` → `next_key`, `get_api_key`, `image_model_ids`, `max_concurrent_jobs` |
| Handlers | `studio_task_handlers.py` (`_job_media_key`, `_fresh_media_key`, timing logs) |
| Job start / slots | `studio_jobs.py` (postgres preferred; storage fallback) |
| Enqueue | `studio_enqueue.py` |
| Browser poll | `static/js/studio_jobs.js` (400ms image / 800ms video; failed-on-404 body) |
| Jobs SQL | `migrations/20260710_generation_jobs.sql` |

---

## When Nick says “make it fastest” / “check if optimize stuck”

1. Load this skill + **key silos**.
2. Claim Backend in `HANDOFFS/ACTIVE_AGENTS.md`.
3. **Verify live:** deploy commit, `task-handlers`, Render logs via `~/claude/keys.txt`.
4. Measure: pure xAI image should be ~5–15s; if site is 1–3 min, hunt in order:
   1. Poll 404 hang on failed jobs
   2. Stacked timeouts (should be gone post-e96de9f)
   3. Missing `generation_jobs` table (storage fallback)
   4. Free-tier cold start / deploy restart
   5. Content moderation (fast fail — not “slow”)
   6. Double key / queue stuck
5. Change only gen path files listed above.
6. Smoke: `GET /percfectstudios/task-handlers` → `key_count` media only.
7. Logbook newest-first; **deploy only with Nick yes**.

---

## Expected wall times (queue empty, healthy media keys)

| Job | Target |
|-----|--------|
| One photo (no refs) | ~10–20s end-to-end |
| One photo + refs | ~15–35s |
| Hard fail (timeout) | ≤35s text / ≤45s refs (not 1–3 min) |
| Content moderated | ~2–10s then clear error in UI (not 3 min “Starting…”) |
| Batch 10 (15 keys) | ~ one wave of image latency, not 10× sequential |
| Video / 360 / arena | Dominated by xAI render; **detect done within ~1–3s** of completion |

If one photo is still 1–3 minutes with no error → regression in fail-fast, poll hang, or queue stuck — fix before more features.

---

## Ops: pull Render logs (agents)

```bash
# keys in ~/claude/keys.txt — never print secret values
# RENDER_API_KEY=…  RENDER_SERVICE_ID=srv-d8tpb5n7f7vs73fdvur0
# ownerId from GET /v1/services/{serviceId} → ownerId
# GET https://api.render.com/v1/logs?ownerId=…&resource=…&startTime=…&endTime=…&limit=100
```

Filter for: `timeout`, `content-moderated`, `generation_jobs table missing`, `studio job … failed`, `generation-job` 404, `handle_image timing`.

---

## Related

- `percfect-xai-key-silos`
- `percfect-backend`
- `percfect-studio-photos`
- Logbook MAP top of `AI_LOGBOOK.md`
