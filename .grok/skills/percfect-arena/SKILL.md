---
name: percfect-arena
description: >
  Percfect Arena (Colosseum): multi-character scenes, action chips, adult surcharge,
  street picker locations, stage backgrounds, fight/romance flows. Use when Nick says
  arena, Colosseum, fight, face-off, street picker, arena adult, or runs /percfect-arena.
  Related: motion stage skills for grid/pose; characters skill for roster.
---

# Percfect Arena

## Product path

| Item | Truth |
|------|--------|
| URL | `/studios/percfectcharacter/arena` (alias redirect `/studios/arena`) |
| Template | **`templates/percfect_arena.html`** |
| Theme | `body.theme-arena` sand/bronze/ember |
| Street | `/studios/percfectcharacter/arena/street-picker` + search/preview/capture routes |

## What Arena is

- Multi-character **scene generator** (not single-portrait Characters).
- Action chips (Fight/Face-Off/Romance/Dance/etc.) with default backgrounds (e.g. Fight → Colosseum/`arena`).
- Optional **street location** BG via Maps/street capture.
- Costs: base credits + **adult surcharge** via `arena_adult_surcharge()` in `app.py`.
- Async jobs via `studio_jobs` kind often `arena` / related handlers.

## Critical files

| File | Role |
|------|------|
| `templates/percfect_arena.html` | Main UI, chips, generate, extend |
| `app.py` | Arena routes, `arena_action_prompt`, surcharge, street endpoints |
| `studio_task_handlers.py` | `arena`, `fight`, `extend` handlers as registered |
| `static/js/studio_jobs.js` | Poll long-running arena jobs |
| `templates/arena_street_picker.html` | Location UI if separate |

## Rules

1. Do **not** restyle the whole page when Nick asks for one chip/BG fix.
2. Keep credit math honest (wallet + adult surcharge).
3. Image gen uses **`XAI_API_KEYS` only** (`percfect-xai-key-silos`).
4. Log in `AI_LOGBOOK.md`. Prefer one Render push.

## Related skills

- `percfect-characters` — roster / who enters the arena
- `percfect-motion-studio` / `percfect-3d-stage` / `percfect-stage-overlay` — stage geometry
- `percfect-backend` — jobs/routes patterns
- `percfect-frontend` — theme tokens, layout
