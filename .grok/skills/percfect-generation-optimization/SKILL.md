---
name: percfect-generation-optimization
description: >
  Make Percfect Studio generation as fast as possible: Photos, Videos, Arena,
  360 spin, characters, batch, motion BG fill — keys, task handlers, fail-fast,
  GO scale (GO-0…GO-5), parallel slots, video poll, persist. Use when Nick says
  optimize generation, speed up gens, GO scale, generation optimization, fastest
  possible, or runs /percfect-generation-optimization. Always load
  percfect-xai-key-silos first. Not UI redesign. Deploy only with Nick yes.
---

# Percfect Generation Optimization

**Mission:** Shortest time from user click → result URL, on every surface that uses xAI.

**Always load with:** `percfect-xai-key-silos`  
**Often with:** `percfect-backend`, `percfect-studio-photos`  
**Handoff:** `HANDOFFS/06_BACKEND.md` (GO scale lives there too)

You own **speed of gen paths**. You do **not** redesign UI or mix API key silos.

---

## GO scale (required — score every speed change)

| Level | Name | Requirement | Target (queue empty) |
|-------|------|-------------|----------------------|
| **GO-0** | Broken / baseline | Works but slow, double-burn keys, stacked timeouts | Fix immediately |
| **GO-1** | Fail-fast image | No 75s+quality ladder; tight timeouts; content filter aborts | One photo **≤20s** wall |
| **GO-2** | Key-parallel | Single-shot uses `_job_media_key`; batch/threads use `_fresh_media_key` / `next_key` | Batch 10 ≈ one wave |
| **GO-3** | Video snappy poll | Adaptive poll 0→1s→2s→3s; same key submit+poll | Detect done **≤3s** after xAI finishes |
| **GO-4** | Multi-step parallel | Character extras / independent shots parallel across keys | Pack angles not fully sequential |
| **GO-5** | Ops + all surfaces | Timing logs; every xAI handler on GO-1–4; task-handlers silos clear | Motion BG fill, extend, arena, spin included |

**Rule:** Do not claim “optimized” unless the touched surface meets the matching GO level.  
**Motion extract/retarget** stay GO-N/A (no xAI). **`motion_save_background` fill** must meet **GO-1 + GO-2** (same as Photos).

Also documented in: `HANDOFFS/06_BACKEND.md` → section **Generation Optimization (GO scale)**.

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
2. Single-shot handlers (`image`, `trading_card`, video helpers): **`api_key=get_api_key()`** — never a second `next_key()` (double-burn skips keys and wastes RR).
3. Thread-pool batch: each worker **`next_key()`** (ContextVar does not cross threads).
4. Cap concurrent jobs ≈ `len(XAI_API_KEYS)` via `max_concurrent_jobs()`.

### 2. Image path (`generate_image_xai`)

1. Default model: `grok-imagine-image` only.
2. Quality model **only** if `XAI_IMAGE_MODEL_QUALITY` is set — never auto-chain after timeout.
3. Tight timeouts (~40s text, ~55s with refs). Happy path at xAI is ~5s.
4. Content filter / hard error → **raise immediately** (no second full wait).
5. Timeout → fail fast; do **not** climb a second model for another minute.
6. Log timings: `xai=…s persist=…s` on `handle_image`.

### 3. Video path (`generate_video_xai` / extend / spin / arena)

1. One Bearer key for submit **and** all polls.
2. Adaptive poll: **1s** first ~20s, **2s** until ~90s, then **3s** (not fixed 5s forever).
3. Fail fast on moderation / failed status.
4. Ensure start frame is **public HTTPS** (`_public_image_url_for_xai`) before submit.
5. Shared helper: `_poll_xai_video_job` — use it for video + extend so all pages get the same speed.

### 4. Queue / workers

1. Web default: `STUDIO_INLINE_WORKERS=1` so jobs run in-process (no orphan pending).
2. If `STUDIO_QUEUE_BACKEND=postgres` and inline off, worker process **must** be alive or gens sit forever.
3. Browser poll: snappy for images (~400–600ms); longer deadline only for video/batch/character packs.

### 5. Persist / rehost

1. Rehost data-URI refs **before** enqueue (small payload).
2. Persist result once; download timeout tight (~25–30s), not 60s default hang.
3. Skip re-upload if URL already on Supabase public storage.

---

## Anti-patterns (never)

- 75s timeout → try quality model another 60s (1–3 min one photo)
- `next_key()` in job runner **and** handler for the same single image
- Chat/TTS keys in `XAI_API_KEYS`
- Fixed `sleep(5)` video poll for 96 iterations when job finished long ago
- Five deploys thrashing Render while “optimizing”
- Pasting full API keys into chat or logbook

---

## Code anchors

| What | Where |
|------|--------|
| Image gen | `app.py` → `generate_image_xai` |
| Video gen + poll | `app.py` → `generate_video_xai`, `extend_video_xai`, `_poll_xai_video_job` |
| Keys | `xai_keys.py` → `next_key`, `get_api_key`, `image_model_ids`, `max_concurrent_jobs` |
| Handlers | `studio_task_handlers.py` |
| Job start / slots | `studio_jobs.py` |
| Enqueue | `studio_enqueue.py` |
| Browser poll | `static/js/studio_jobs.js` |

---

## When Nick says “make it fastest”

1. Load this skill + **key silos**.
2. Claim Backend in `HANDOFFS/ACTIVE_AGENTS.md`.
3. Measure: pure xAI image should be ~5s; if site is 1–3 min, hunt timeout ladder / queue / double key, not “Render GPU.”
4. Change only gen path files listed above.
5. Smoke: `GET /percfectstudios/task-handlers` → `key_count` media only.
6. Logbook newest-first; **deploy only with Nick yes**.

---

## Expected wall times (queue empty, healthy media keys)

| Job | Target |
|-----|--------|
| One photo (no refs) | ~10–20s end-to-end |
| One photo + refs | ~15–35s |
| Batch 10 (15 keys) | ~ one wave of image latency, not 10× sequential |
| Video / 360 / arena | Dominated by xAI render; **detect done within ~1–3s** of completion |

If one photo is still 1–3 minutes → regression in fail-fast or queue stuck — fix before more features.

---

## Related

- `percfect-xai-key-silos`
- `percfect-backend`
- `percfect-studio-photos`
- Logbook MAP top of `AI_LOGBOOK.md`
