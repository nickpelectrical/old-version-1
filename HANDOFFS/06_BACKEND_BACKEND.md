# BACKEND LANE — BACKEND HANDOFF SHEET

**Lane:** Flask, jobs queue, keys, wallet, Supabase, xAI gen core  
**Files:** `app.py` · `studio_task_handlers.py` · `studio_jobs.py` · `studio_enqueue.py` · `credit_wallet.py` · `xai_keys.py`

**Parent:** [06_BACKEND.md](06_BACKEND.md) · **Frontend contracts:** [06_BACKEND_FRONTEND.md](06_BACKEND_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches **shared backend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.  
Product-specific prompts → that product’s `NN_*_BACKEND.md` (Characters prompts = Nick’s password only).

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Job queue

```python
# studio_enqueue.enqueue(studio_jobs, user_id, kind, payload)
# studio_jobs.py — 5 parallel slots, ContextVar key binding
# @register("kind") in studio_task_handlers.py
```

### Key silos (`xai_keys.py`)

```text
XAI_API_KEYS        → image/video only
XAI_VANESSA_API_KEY → chat only
XAI_TTS_API_KEY     → TTS only
```

### Image core (`app.py`)

```python
generate_image_xai(prompt, image_url, aspect_ratio, force_aspect=False, ...)
# Characters: force_aspect=True via _generate_character_xai only
# Photos: force_aspect=False (refs keep aspect)
```

### GO scale

```text
GO-0 … GO-5 — see 06_BACKEND.md + percfect-generation-optimization skill
Image timeouts: 35s / 45s / 55s (e96de9f)
```

### Wallet

```python
# credit_wallet.py — photo_generate_cost, character_generate_cost, PACK costs
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_06_BACKEND_BACKEND](changes/HISTORY_06_BACKEND_BACKEND.md) (20 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_06_BACKEND_BE.md`
