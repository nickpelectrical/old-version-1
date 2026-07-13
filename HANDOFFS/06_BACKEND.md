# DAY HANDOFF — BACKEND ONLY


## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[06_BACKEND_FRONTEND.md](06_BACKEND_FRONTEND.md)** — original code top · [git history](changes/HISTORY_06_BACKEND_FRONTEND) |
| **Backend** | **[06_BACKEND_BACKEND.md](06_BACKEND_BACKEND.md)** — original code top · [git history](changes/HISTORY_06_BACKEND_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** Flask routes contracts, studio jobs, keys, credits wallet, Supabase persistence, gen reliability.  
**You do NOT own:** Visual redesigns, homepage marketing copy, motion MediaPipe algorithms (unless job wiring).

---

## Skills

- `/percfect-backend` (if present)
- `/percfect-xai-key-silos` **required**
- `/percfect-generation-optimization` **required for any gen speed work**
- `/supabase`
- `/test` after multi-handler changes

---

## Generation Optimization (GO scale)

**Source of truth also in skill:** `.grok/skills/percfect-generation-optimization/SKILL.md`  
**Slash:** `/percfect-generation-optimization`

Every agent that touches image/video gen must move work **up** this scale. Report level in ACTIVE_AGENTS / logbook.

| Level | Name | Requirement | Target (queue empty, healthy media keys) |
|-------|------|-------------|------------------------------------------|
| **GO-0** | Broken / baseline | Slow, double `next_key`, stacked timeouts, failed jobs hang UI as 404 | Fix first |
| **GO-1** | Fail-fast image | 35s text / 45s refs; raise on timeout (no shape stack); filter aborts | One photo **≤20s** happy; hard fail **≤45s** |
| **GO-2** | Key-parallel | Job binds one key; single-shot `_job_media_key` / `get_api_key`; parallel workers `next_key` | Batch 10 ≈ one parallel wave |
| **GO-3** | Video snappy poll | Adaptive poll (immediate → 1s → 2s → 3s); same key submit+poll | Notice “done” within **~1–3s** of xAI finish |
| **GO-4** | Multi-step parallel | Independent character/pose gens parallel across keys | Pack not fully sequential |
| **GO-5** | All xAI surfaces | All xAI handlers on GO-1–4; poll returns **failed as 200**; `generation_jobs` table live | Ops: timing logs + Render keys in `HANDOFFS/keys.txt` |

### What must use GO (xAI)

`image` · `batch` · `video` · `extend` · `arena` · `fight` · `spin` · `character_*` (gen/refine/restyle/split) · `trading_card` · `princess_image` · `picture_logo` · `api_video` · **`motion_save_background`** (Imagine fill only)

### What is GO-N/A (no xAI)

`motion_build_character` · `motion_build_character_preview` · `motion_retarget` · `character_adjust` · `api_image` (fal)

### Code anchors

- Helpers: `studio_task_handlers._job_media_key` / `_fresh_media_key`
- Image: `app.generate_image_xai` · Video: `app._poll_xai_video_job`
- Browser: `static/js/studio_jobs.js` (`?v=gen-opt-3`) — poll 400ms image; never hang on failed-as-404
- Image timeouts: `app.generate_image_xai` **35s / 45s / 55s** + raise on timeout (commit `e96de9f`)
- Job poll routes: **404 only if job missing** — not when `status=failed` has error text

**Do not** mix chat/TTS keys into `XAI_API_KEYS`. Deploy only with Nick yes + deploy lock.

---

## How it works

1. Route receives form/JSON → validates credits → `enqueue(studio_jobs, user, kind, payload)`.
2. Worker (inline or postgres claim) runs `studio_task_handlers.dispatch(kind)`.
3. Handler calls xAI with **explicit image key** or support key by role.
4. Persist media to Supabase `previews`; insert `generations`; return job result.
5. Browser polls `/percfectstudios/generation-job/<id>`.

## Key files

- `app.py` — routes, `generate_image_xai`, `_support_agent_key`, persist helpers
- `xai_keys.py` — **IMAGE only**
- `studio_jobs.py`, `studio_enqueue.py`, `studio_task_handlers.py`
- `credit_wallet.py`
- `studio_worker.py` if separate workers

## Integration with other lanes

| Other lane | You provide | They provide |
|------------|-------------|--------------|
| Photos/Characters/Arena | Stable routes + job kinds + costs | Payload fields, UI only |
| Support | TTS/chat key resolution only | UI/voice UX |
| Frontend | JSON shapes for jobs | No charge logic |

## Parallel rules

- Claim in `ACTIVE_AGENTS.md`
- If Photos day needs a route fix → coordinate; don’t both rewrite `generate_image_xai` blindly
- **Deploy lock** before push

## Smoke

```bash
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers
# key_count > 0, handlers include image, batch, character_*, arena, …
```

## Do NOT

- Mix keys
- Redesign templates
- Five deploys in a row
