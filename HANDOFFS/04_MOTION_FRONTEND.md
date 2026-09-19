# MOTION — FRONTEND HANDOFF SHEET

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**Lane:** Percfect Motion UI  
**Live:** https://percfectstudios.onrender.com/studios/percfectmotion  
**Main file:** `/Users/nickperc/percfectstudios/templates/percfectmotion.html`  
**Also:** `static/js/percfect_stage_*.js` (if present) · `studio_jobs.js`

**Parent:** [04_MOTION.md](04_MOTION.md) · **Backend:** [04_MOTION_BACKEND.md](04_MOTION_BACKEND.md)

---

## ⛔ LAW

Anyone who touches Motion **frontend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Upload path

```javascript
// Direct POST to Render for large video (bypass Vercel body limit)
// analyze-motion → async job poll
```

### UI surfaces

| Surface | Purpose |
|---------|---------|
| Video upload / pick | Source clip |
| Stage overlay | Green grid / skeletal preview |
| Character build from extract | Calls character pack handlers |
| BG fill preview | Library + Arena backgrounds |

### Files

| File | Role |
|------|------|
| `percfectmotion.html` | Motion page UI + job wiring |
| `static/js/studio_jobs.js` | Poll motion jobs |

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_04_MOTION_FRONTEND](changes/HISTORY_04_MOTION_FRONTEND.md) (75 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_04_MOTION_FE.md`
