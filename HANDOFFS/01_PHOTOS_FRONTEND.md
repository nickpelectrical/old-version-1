# PHOTOS — FRONTEND HANDOFF SHEET

**Lane:** Percfect Photos UI  
**Live:** https://percfectstudios.onrender.com/percfectstudios/photos  
**Main file:** `/Users/nickperc/percfectstudios/templates/percfectstudios.html` (`studio_mode="photos"`)  
**Also:** `/Users/nickperc/percfectstudios/static/js/studio_jobs.js`

**Parent:** [01_PHOTOS.md](01_PHOTOS.md) · **Backend:** [01_PHOTOS_BACKEND.md](01_PHOTOS_BACKEND.md)

---

## ⛔ LAW

Anyone who touches Photos **frontend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**. Do not overwrite ORIGINAL CODE without Nick.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Routes (client)

```javascript
// Single
POST /percfectstudios/generate-image
// Batch ×10
POST /percfectstudios/generate-batch
// Poll
PercfectStudioJobs.poll('/percfectstudios/generation-job/<id>')
```

### Ref emojis → backend tags

```javascript
// User clicks filled ref slot → 📸1️⃣ 📸2️⃣ 📸3️⃣ in prompt
// Backend maps to <IMAGE_1> <IMAGE_2> <IMAGE_3> (server-side in app.py)
```

### Size / aspect chip

```javascript
// aspect_ratio: auto | 1:1 | 9:16 | 16:9 | …
// Photos: with refs → API omits aspect (match ref); chip is UI only unless no refs
```

### Files

| File | Role |
|------|------|
| `templates/percfectstudios.html` | Photos UI + generate/batch JS |
| `static/js/studio_jobs.js` | Async job poll (shared) |

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_01_PHOTOS_FRONTEND](changes/HISTORY_01_PHOTOS_FRONTEND.md) (75 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_01_PHOTOS_FE.md`
