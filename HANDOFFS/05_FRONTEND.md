# DAY HANDOFF — FRONTEND / LAYOUT ONLY


## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[05_FRONTEND_FRONTEND.md](05_FRONTEND_FRONTEND.md)** — original code top · [git history](changes/HISTORY_05_FRONTEND_FRONTEND) |
| **Backend** | **[05_FRONTEND_BACKEND.md](05_FRONTEND_BACKEND.md)** — original code top · [git history](changes/HISTORY_05_FRONTEND_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** Layout, themes, shared chrome, nav, z-index, mobile feel, visual polish **without** changing generation logic.  
**You do NOT own:** API keys, job handlers, xAI calls, credit math logic (display only), motion algorithm.

---

## Read

1. `AI_START_HERE.md` + MAP in `AI_LOGBOOK.md`
2. This file
3. Skills: `/percfect-frontend` · generic `/frontend-design` · integrate: `/percfect-site-integrate` if mocks → live

---

## Scope

| In | Out |
|----|-----|
| Templates HTML/CSS structure | `generate_image_xai` logic |
| `static/css/*`, theme classes | Key silos |
| `base.html` shared chrome (careful) | Supabase schema |
| Library sidebar position/style | Job queue backend |
| Vanessa FAB position only (not voice API) | TTS/chat keys |
| Hub cards as buttons / links | New gen models |

## Live vs mock

- Prefer **live** templates (`percfect_*.html`, `percfectstudios.html`)
- Mocks: `frontend_previews/`, `*_live.html` — integrate carefully; don’t ship mock-only paths by mistake

## Shared chrome (easy to break)

- Library 📚 → **bottom-right**
- Vanessa FAB → **bottom-left** (under library z-index when both open)
- Credit pills: show real wallet numbers from template context
- Studio nav links must hit real routes

## Your files (prefer stay here)

- `templates/base.html` (minimal, log loudly)
- Surface templates **CSS/markup only**
- `static/css/*`, assets
- Partials for library / header if layout-only

## Do

- One surface at a time if Nick is frustrated
- Match theme tokens (photos cyan, arena bronze, characters magenta, etc.)

## Do NOT

- “Fix gen while I’m in the template”
- Homepage unless assigned homepage day (`08_HOMEPAGE.md`)
- Force-push thrash — one intentional ship

## Done checklist

- [ ] Visual/layout only (or Nick approved exception)
- [ ] Logbook
- [ ] Screens / URLs for Nick to look at
