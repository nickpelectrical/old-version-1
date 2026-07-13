# DAY HANDOFF — PHOTOS ONLY


## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[01_PHOTOS_FRONTEND.md](01_PHOTOS_FRONTEND.md)** — original code top · [git history](changes/HISTORY_01_PHOTOS_FRONTEND) |
| **Backend** | **[01_PHOTOS_BACKEND.md](01_PHOTOS_BACKEND.md)** — original code top · [git history](changes/HISTORY_01_PHOTOS_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** Percfect Pictures / Photos studio.  
**You do NOT own:** Characters, Arena, Motion, Vanessa, homepage, motion analyzer.

---

## Read

1. `AI_START_HERE.md` + key MAP in `AI_LOGBOOK.md`
2. This file
3. Skill: `/percfect-studio-photos` + `/percfect-xai-key-silos` if touching keys

---

## Product path

| Item | Truth |
|------|--------|
| URL | `/percfectstudios/photos` |
| Template | **`templates/percfectstudios.html`** (`studio_mode="photos"`) |
| Not product | `photos_live.html` (mock only) |
| Generate | `POST /percfectstudios/generate-image` |
| Batch | `POST /percfectstudios/generate-batch` |
| Poll | `/percfectstudios/generation-job/<id>` via `static/js/studio_jobs.js` |

## Your files (prefer stay here)

- `templates/percfectstudios.html` (photo UI sections)
- `static/js/studio_jobs.js`
- `app.py` — only generate-image / batch / image helpers (`generate_image_xai`, ref tags, rehost)
- `studio_task_handlers.py` — `handle_image`, `handle_batch`
- `xai_keys.py` — **image pool only**
- `credit_wallet.py` — photo cost

## Working truths (2026-07-12)

- Live gen works: single, batch×10, refs+📸 emojis (15 image keys)
- Refs: click filled slot → `📸`+`1️⃣`; backend → `<IMAGE_N>`
- Rehost data URIs before job enqueue
- Explicit `api_key=next_key()` on single + batch

## Do

- Fix generate/batch/refs/size chips/credits display for photos
- Smoke after change: task-handlers key_count + one generate if possible

## Do NOT

- Touch Vanessa, Characters, Arena, Motion templates
- Put voice/chat keys in image pool
- “Improve” homepage

## Done checklist

- [ ] Only photo-related files in the diff
- [ ] Logbook entry
- [ ] Deploy only if Nick said ship
- [ ] Tell Nick: what fixed + URL to test
