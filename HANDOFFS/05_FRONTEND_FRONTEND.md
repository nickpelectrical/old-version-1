# FRONTEND CHROME — FRONTEND HANDOFF SHEET

**Lane:** Shared layout, themes, nav, library, z-index (no gen logic)  
**Files:** `templates/base.html` · `static/css/*` · partials · hub templates

**Parent:** [05_FRONTEND.md](05_FRONTEND.md) · **Backend:** [05_FRONTEND_BACKEND.md](05_FRONTEND_BACKEND.md)

---

## ⛔ LAW

Anyone who touches shared **frontend chrome** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Chrome positions (do not swap)

| Element | Position |
|---------|----------|
| User library 📚 | **bottom-right** |
| Vanessa FAB | **bottom-left** (under library when both open) |
| Credit pills | Nav — real wallet from template context |

### Theme classes

```text
theme-photos · theme-characters · theme-arena · theme-motion · theme-videos
```

### Hub

```text
templates/percfect_studio_hub.html — studio tile links
```

### Files (prefer layout-only diffs)

| File | Role |
|------|------|
| `templates/base.html` | Shared shell |
| `static/css/*` | Tokens, studio themes |
| `templates/partials/user_library_sidebar.html` | Library chrome |
| `static/js/user_library_sidebar.js` | Library behavior |

### Do NOT touch here

- `generate_image_xai`, job handlers, key silos, CHARACTER_* prompts

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_05_FRONTEND_FRONTEND](changes/HISTORY_05_FRONTEND_FRONTEND.md) (88 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_05_CHROME_FE.md`
