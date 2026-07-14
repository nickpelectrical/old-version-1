# MOTION — BACKEND HANDOFF SHEET

**Lane:** Motion analyzer, retarget, build-character, BG fill  
**Files:** `motion_analyzer/` · `app.py` (motion routes) · `studio_task_handlers.py` (motion_*) · `poyo_client.py` · `motion_bg_extract.py`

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
| `motion_save_background` | **Yes** | `MOTION_BG_FILL_PROMPT` + `generate_image_xai` (GO-1/2) |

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

### Video background removal (PoYo primary)

| Piece | Path |
|-------|------|
| Client | `poyo_client.py` — model `poyo-ai/video-background-removal` |
| Orchestration | `motion_bg_extract.py` · `motion_analyze_poyo.py` |
| Auth | `POYO_API_KEY` env (Render — already set) |
| Fallback | MediaPipe analyzer character plate (`bg_removal_engine=mediapipe`) |
| Response fields | `engine`, `bg_removal_engine` ∈ {`poyo`,`mediapipe`} |

**app.py wiring (after MOTION_ANALYZER_URL proxy returns JSON):**

```python
from motion_analyze_poyo import enrich_analysis_with_poyo_bg

# public_source_url = durable https of the uploaded source clip
data = enrich_analysis_with_poyo_bg(
    data,
    public_source_url,
    rehost_video=lambda url, kind="video": _rehost_motion_asset(url, kind=kind),
)
```

Do **not** use pollo.ai / `pollo_client.py` (rejected vendor).

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_04_MOTION_BACKEND](changes/HISTORY_04_MOTION_BACKEND.md) (393 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_04_MOTION_BE.md`

---

## AGENT NOTES (bottom — append only)

**2026-07-14 · grok-build · PoYo video BG removal (poyo-ai/video-background-removal) as primary character-plate engine; MediaPipe fallback; engine reported on analyze response. Files: poyo_client.py, motion_bg_extract.py, motion_analyze_poyo.py, motion_analyzer v2.8.2. Wire enrich_analysis_with_poyo_bg in app.py /api/analyze-motion after analyzer proxy (see snippet above). ·** `pending PR`
