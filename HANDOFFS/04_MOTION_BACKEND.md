# MOTION — BACKEND HANDOFF SHEET

**Lane:** Motion analyzer, retarget, build-character, BG fill  
**Files:** `motion_analyzer/` · `app.py` (motion routes) · `studio_task_handlers.py` (motion_*)

**Parent:** [04_MOTION.md](04_MOTION.md) · **Frontend:** [04_MOTION_FRONTEND.md](04_MOTION_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches Motion **backend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Job kinds

| Job | xAI? | Notes |
|-----|------|-------|
| `motion_retarget` | No | Local MediaPipe / `motion_retarget` |
| `motion_build_character` | No | Calls character pack handlers |
| `motion_build_character_preview` | No | 1-credit preview |
| `motion_save_background` | **Pollo first, xAI fallback** | `MOTION_BG_FILL_PROMPT` via `pollo_client` (POYO_API_KEY, cheap model) → `generate_image_xai` if Pollo fails |

### Handlers (anchors)

```python
handle_motion_retarget
handle_motion_build_character
handle_motion_build_character_preview
handle_motion_save_background
```

### BG fill prompt (`app.py`)

```python
MOTION_BG_FILL_PROMPT = (
    "Using the reference images above, re-create a complete empty background..."
)
```

### Analyzer

```text
motion_analyzer/ — PercfectMotionAnalyzer v2, dual-character split, masks
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_04_MOTION_BACKEND](changes/HISTORY_04_MOTION_BACKEND.md) (393 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_04_MOTION_BE.md`

---

**2026-07-14 · Grok Build · task 0044f472** — `motion_save_background` now prefers Pollo cheap/fast image model (`pollo_client.py`, env `POYO_API_KEY`, model override `POLLO_CHEAP_IMAGE_MODEL` default `flux/schnell`); existing xAI `generate_image_xai` path retained as automatic fallback. No routes/pages removed. Response includes `fill_engine` (`pollo`|`xai`).
