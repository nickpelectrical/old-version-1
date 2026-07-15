# CHANGELOG notes (agent handoffs)

## 2026-07-15 — P0 PERF: gen timing + slot scale + fast-lane (task 5)

**Branch:** `p0-gen-timing-slots`  
**Do not merge without VP review + live TESTED.**

### What changed
1. **`gen_timing.py`** — structured `GEN_TIMING` logs: stages enqueued→claimed→xai_start→xai_done→persist→done; deltas `queue_wait_ms`, `xai_ms`, `persist_ms`, `total_ms`; meta: queue_depth, busy_slots, max_slots, key_tail (last 6), model, heavy flag. Bound via ContextVar from job runner.
2. **`studio_jobs.py`** — slots = `STUDIO_JOB_SLOTS` or `min(keys,15)` (was often stuck at 5). Fast-lane: `FAST_LANE_SLOTS` (default max(2,min(4,slots//4))) reserved for single-image kinds (`character_one`, `image`, etc.) so step-1 photos do not wait behind arena/video. Heavy jobs requeued if claimed on a fast-only worker slot. Timing attached as `result._timing`.
3. **`studio_enqueue.py`** — stamps `_enqueued_mono` / logs `GEN_TIMING event=enqueued`.
4. **`studio_task_handlers.py`** — marks xai_start/done + persist on character_one, character_finalize, arena, video, spin, image, batch, etc.
5. **`studio_worker.py`** — logs slot/heavy/fast_lane on boot.

### Deploy-sensitive
- Set **`STUDIO_JOB_SLOTS=15`** on Render web + worker (or omit to auto min(keys,15)).
- Optional **`FAST_LANE_SLOTS=3`**.
- Restart **studio worker** process after deploy so new slot count applies.
- **app.py video poll** not in this PR scope (handlers measure wall xai_ms around `generate_video_xai`). If `xai_ms` >> 60s with empty queue, next PR: audit `_poll_xai_video_job` adaptive intervals (suspect commit 414bbe8).

### TESTED (required before merge)
```bash
# After deploy + worker restart:
# 1) Confirm slots
# Render logs should show: studio_jobs slots max=15 heavy_cap=… fast_lane=…

# 2) Idle character step 1 (single photo)
# Expect GEN_TIMING kind=character_one … deltas[queue_wait_ms=<2000,xai_ms=10000-25000,total_ms=10000-30000]
# Target: total ~10-25s when queue empty

# 3) Arena video
# Expect GEN_TIMING kind=arena … xai_ms ~45-60s baseline (Nick), queue_wait_ms small if not saturated
# If total 266s: read queue_wait_ms vs xai_ms — if queue_wait large, slots/worker; if xai large, poll/model

# 4) Concurrent: start 2 arena videos then 1 character_one
# character_one should claim a fast-lane slot (heavy=0) without waiting full video

grep GEN_TIMING  # on Render logs
```

### Not done / follow-ups
- Wire `xai_first_poll` + actual poll_interval_ms inside `app.py` `_poll_xai_video_job` (needs app.py edit).
- Rate-limit (429) key cooldown instrumentation in `xai_keys.py` if logs show silent 60s retries.
