# PHOTOS — BACKEND HANDOFF SHEET

**Lane:** Percfect Photos API / jobs  
**Files:** `app.py` (generate routes) · `studio_task_handlers.py` (`image`, `batch`) · `credit_wallet.py` · `xai_keys.py`

**Parent:** [01_PHOTOS.md](01_PHOTOS.md) · **Frontend:** [01_PHOTOS_FRONTEND.md](01_PHOTOS_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches Photos **backend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**. Do not overwrite ORIGINAL CODE without Nick.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Handlers (`studio_task_handlers.py`)

```python
@register("image")
def handle_image(user_id, payload):
    refs = _photo_source_images(payload)
    aspect_ratio = payload.get("aspect_ratio") or "auto"
    result = _generate_photo_xai(a, full_prompt, refs, aspect_ratio=aspect_ratio, api_key=_job_media_key())

@register("batch")
def handle_batch(user_id, payload):
    # parallel workers — next_key() per image in pool
```

### Photo xAI (no force_aspect — refs match source aspect)

```python
def _generate_photo_xai(a, full_prompt, refs, aspect_ratio="auto", api_key=None):
    # force_aspect=False — do not stretch refs to match size chip
```

### Key rule

```python
# Image gen: XAI_API_KEYS pool only — never chat/TTS keys
# Job binds _job_media_key() — do not double next_key() in same request
```

### GO scale

Photos uses **GO-1 + GO-2** — see `06_BACKEND.md` / `percfect-generation-optimization` skill.

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_01_PHOTOS_BACKEND](changes/HISTORY_01_PHOTOS_BACKEND.md) (61 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_01_PHOTOS_BE.md`
