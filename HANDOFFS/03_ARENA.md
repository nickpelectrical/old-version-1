# DAY HANDOFF — ARENA ONLY


## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[03_ARENA_FRONTEND.md](03_ARENA_FRONTEND.md)** — original code top · [git history](changes/HISTORY_03_ARENA_FRONTEND) |
| **Backend** | **[03_ARENA_BACKEND.md](03_ARENA_BACKEND.md)** — original code top · [git history](changes/HISTORY_03_ARENA_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** Percfect Arena (Colosseum scenes, action chips, street locations, adult surcharge, fight/romance flows).  
**You do NOT own:** Characters roster builder (except consuming roster), Photos, Motion analyzer pipeline, support agents, homepage.

---

## Read

1. `AI_START_HERE.md` + key MAP in `AI_LOGBOOK.md`
2. This file
3. Skill: `/percfect-arena` when present

---

## Product path

| Item | Truth |
|------|--------|
| URL | `/studios/percfectcharacter/arena` |
| Alias | `/studios/arena` → redirect |
| Template | **`templates/percfect_arena.html`** |
| Theme | `body.theme-arena` sand/bronze/ember |
| Street | `arena_street_picker.html` + street-search/preview/capture routes |

## What works / care about

- Action chips (Fight/Face-Off default Colosseum; Romance/Dance/etc. stages)
- Multi-character scene prompts (`arena_action_prompt` in `app.py`)
- Adult surcharge: `arena_adult_surcharge()`
- Async job kinds: `arena`, `fight`, `extend` (check `studio_task_handlers`)
- Long poll budgets in `studio_jobs.js` for video-ish work

## Your files (prefer stay here)

- `templates/percfect_arena.html`
- `templates/arena_street_picker.html`
- `app.py` — arena / street / surcharge helpers only
- `studio_task_handlers.py` — arena/fight/extend only

## Do

- Fix chips, BGs, generate reliability, costs, street picker
- Keep credits honest

## Do NOT

- Rewrite Characters hero or Photos
- Touch motion MediaPipe stack unless Nick explicitly says arena stage needs motion output
- Mix keys — image pool only for gen

## Done checklist

- [ ] Arena-only diff
- [ ] Logbook
- [ ] Test URL `/studios/percfectcharacter/arena`
