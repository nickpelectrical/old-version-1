# ARENA — FRONTEND HANDOFF SHEET

**Lane:** Percfect Arena UI  
**Live:** https://percfectstudios.onrender.com/studios/percfectcharacter/arena  
**Main file:** `/Users/nickperc/percfectstudios/templates/percfect_arena.html`  
**Also:** `templates/arena_street_picker.html` · `static/js/studio_jobs.js`

**Parent:** [03_ARENA.md](03_ARENA.md) · **Backend:** [03_ARENA_BACKEND.md](03_ARENA_BACKEND.md)

---

## ⛔ LAW

Anyone who touches Arena **frontend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Theme

```html
<body class="theme-arena">  <!-- sand / bronze / ember -->
```

### Product flow

| Step | UI |
|------|-----|
| Pick roster fighters | 2–3 character picker (library API) |
| Action chips | Fight, Romance, Dance, Face-Off, Lewd, scenarios |
| Background | Preset dropdown + street picker |
| Generate | Async job → long poll budget in `studio_jobs.js` |

### Street picker

```text
arena_street_picker.html → street-search / preview / capture routes
```

### Files

| File | Role |
|------|------|
| `percfect_arena.html` | Main Arena stage UI |
| `arena_street_picker.html` | Globe / street snap modal |

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_03_ARENA_FRONTEND](changes/HISTORY_03_ARENA_FRONTEND.md) (72 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_03_ARENA_FE.md`
