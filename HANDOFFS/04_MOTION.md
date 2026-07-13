# DAY HANDOFF — MOTION ONLY


## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[04_MOTION_FRONTEND.md](04_MOTION_FRONTEND.md)** — original code top · [git history](changes/HISTORY_04_MOTION_FRONTEND) |
| **Backend** | **[04_MOTION_BACKEND.md](04_MOTION_BACKEND.md)** — original code top · [git history](changes/HISTORY_04_MOTION_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** Percfect Motion — analyzer, retarget, character build from motion, stage/grid, backgrounds.  
**You do NOT own:** Photos UI, Characters baseball cards, Arena chips (unless wiring motion output), Vanessa, homepage.

---

## Read

1. `AI_START_HERE.md` + key MAP in `AI_LOGBOOK.md`
2. This file
3. Skills as needed:
   - `/percfect-motion-detect` — MediaPipe, dual character, color spotting
   - `/percfect-character-mapping` — place roster on stage
   - `/percfect-skeletal-align` — pose/limbs
   - `/percfect-3d-stage` — real 3D stage
   - `/percfect-stage-overlay` — green grid overlay
   - `/percfect-spatial-diy` — geometry math
   - `/percfect-generation-optimization` — **only** for `motion_save_background` Imagine fill (GO scale)

---

## Product path

| Item | Truth |
|------|--------|
| URL | `/studios/percfectmotion` |
| Template | **`templates/percfectmotion.html`** |
| Analyzer | `motion_analyzer/` (Python service / client pieces) |
| Job kinds | `motion_retarget`, `motion_build_character`, `motion_build_character_preview`, `motion_save_background`, … |

## xAI vs local (GO scale)

| Job | xAI? | GO |
|-----|------|-----|
| `motion_build_*`, `motion_retarget` | **No** — local extract / MediaPipe | **GO-N/A** |
| `motion_save_background` | **Yes** — fill-in plate via `generate_image_xai` | **GO-1 + GO-2** same as Photos (`_job_media_key`, fail-fast) |

Full GO scale table: `HANDOFFS/06_BACKEND.md` + skill `percfect-generation-optimization`.

## Your files (prefer stay here)

- `templates/percfectmotion.html`
- `motion_analyzer/**`
- `static/js/percfect_stage_*.js` (if used)
- `app.py` — only `/studios/percfectmotion*` routes
- `studio_task_handlers.py` — motion_* handlers only
- Stage assets under `static/backgrounds/` if needed

## Product note

- Marketing may label Motion **“still in development”** — don’t over-promise on homepage (homepage day).
- Prefer correctness of feet/scale/pose over visual chrome thrash.

## Do

- Fix analyzer, retarget, dual-character split, stage placement, save background
- Log motion-specific failures clearly

## Do NOT

- Rewrite Arena template “to match”
- Change global credit system unless motion costs are broken
- Use chat/TTS keys for anything

## Done checklist

- [ ] Motion-only scope
- [ ] Logbook
- [ ] How Nick tests: `/studios/percfectmotion`
