# BACKEND LANE — FRONTEND CONTRACTS SHEET

**Lane:** JS/API contracts the backend must honor (poll, errors, credits display)  
**Files:** `static/js/studio_jobs.js` · client fetch paths · error shapes

**Parent:** [06_BACKEND.md](06_BACKEND.md) · **Backend:** [06_BACKEND_BACKEND.md](06_BACKEND_BACKEND.md)

---

## ⛔ LAW

Anyone who touches **client↔server contracts** from the backend lane appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.  
Full UI layout → `05_FRONTEND_FRONTEND.md`.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Job poll (`studio_jobs.js`)

```javascript
// POST enqueue → { job_id }
// GET /percfectstudios/generation-job/<id>
// status: queued | running | done | failed
// failed MUST return 200 + error text (not 404 hang)
// Image poll: ~400ms start; video: adaptive 1s→3s
```

### Job POST paths

```text
/percfectstudios/generate-image
/percfectstudios/generate-batch
/studios/percfectcharacter/generate-one
… per studio_task_handlers @register kinds
```

### Error contract

```json
{ "error": "human message", "needed": 5 }  // 402 credits
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_06_BACKEND_FRONTEND](changes/HISTORY_06_BACKEND_FRONTEND.md) (17 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_06_BACKEND_FE.md`
