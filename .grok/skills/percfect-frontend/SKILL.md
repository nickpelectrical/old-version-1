---
name: percfect-frontend
description: >
  Percfect Studio frontend conventions: Flask templates, theme tokens, live vs mock
  pages, hub navigation, shared chrome (library, Vanessa FAB, credits pills), and
  how not to thrash CSS. Use when Nick says frontend, UI, layout, theme, mock,
  hub, base.html, button, hero page look, or runs /percfect-frontend.
---

# Percfect Frontend (Studio)

## Stack

- Server-rendered **Jinja templates** under `templates/`
- Static: `static/css/*`, `static/js/*`, `static/assets/*`
- Shared chrome: `templates/base.html`, partials (library, Vanessa)
- Design lab mocks: `frontend_previews/` — **not live** until integrated

## Live vs mock (never confuse)

| Live product | Mock / lab only |
|--------------|-----------------|
| `percfectstudios.html` (photos mode) | `photos_live.html` |
| `percfect_character.html` | `characters_live.html` |
| `percfect_arena.html` | old `frontend_previews/arena.html` |
| `percfectmotion.html` | motion mocks in previews |
| Hub: `percfect_studio_hub.html` / current hub route | `hub_live.html` |

When Nick says “the site”, edit **live** templates first unless he says mock.

## Theme tokens (product)

- Photos: cyan-ish
- Videos: rose
- Characters: magenta
- Arena: sand/bronze/ember (`theme-arena`)
- Prefer existing CSS variables over inventing a third design system mid-task

## Shared UI that every page can break

| Piece | Notes |
|-------|--------|
| User library 📚 | Bottom-right; z-index above content, coordinate with Vanessa |
| Vanessa FAB | Bottom-left, admin-only; do not cover library/character pop-outs |
| Credit pills | Real `picture_credits` / wallet — no fake numbers |
| Studio nav | Hub · Photos · Videos · Characters · Arena · Motion |
| `studio_jobs.js` | Async generate poll — include + cache-bust when changing |

## Rules of engagement with Nick

1. **One surface at a time** if he is angry about thrash.
2. Minimal diffs on `base.html`.
3. Don’t “redesign everything” to fix one button.
4. Homepage marketing is **`percfectai-site`** + `python3 deploy.py` — not this skill’s primary target (`percfect-site-integrate`).

## Related

- `frontend-design` — generic UI craft
- `percfect-site-integrate` — mocks → live + dual deploy
- Surface skills: photos, characters, arena, motion-studio, support-agency
