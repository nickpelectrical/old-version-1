---
name: percfect-characters
description: >
  Percfect Characters hero page: roster, multi-ref generate, refine/restyle/spin,
  versions, character shop, and baseball/trading-card presentation (proto + product
  direction). Use when Nick says characters, roster, restyle, spin, trading cards,
  baseball cards, character hero, generate-one, or runs /percfect-characters.
---

# Percfect Characters (+ baseball / trading cards)

## Product path

| Item | Truth |
|------|--------|
| Main URL | `/studios/percfectcharacter` |
| Template | **`templates/percfect_character.html`** (real product; not mock-only) |
| Mock | `characters_live.html` / `-mock` routes — design reference |
| Shop | `templates/character_shop.html` |
| Library | User library sidebar + `character_profile.js` |
| Trading cards prototype | `/…` route `proto_trading_cards` → **`templates/proto_trading_cards.html`** |

## Hero page responsibilities

1. **Create** a character: description, 📸 refs (same emoji/`IMAGE_N` pattern as Photos), accuracy options, generate.
2. **Roster**: list saved characters, versions (v1 original, Version 2+ on restyle).
3. **Refine / restyle / split-version / 360 spin** — async job kinds in `studio_task_handlers.py`.
4. **Profile modal**: name, sex, abilities narrative — feeds card-back style data.
5. **Credits**: unified wallet (`picture_credits + video_credits`); `character_generate_cost` / super accuracy.

## Baseball / trading cards (Nick’s direction)

- Prototype: `proto_trading_cards.html` — drag/flip cards, **back = description + 3 abilities**.
- Product goal: **characters on the hero/roster should present as baseball-style trading cards**, not flat anonymous tiles only.
- When building cards:
  - Front: face/art, name, short tag
  - Back: description + **3 abilities** (from profile / AI fields)
  - Keep touch-friendly (flip, drag) and dark gold aesthetic already in prototype
- Do **not** throw away `proto_trading_cards.html` — evolve it into the Characters hero when Nick says ship cards.

## Critical files

| File | Role |
|------|------|
| `templates/percfect_character.html` | Main Characters UI |
| `templates/proto_trading_cards.html` | Baseball card prototype |
| `templates/partials/char_profile_modal.html` | Profile / abilities |
| `static/js/character_profile.js` | Profile save/load |
| `app.py` | `/studios/percfectcharacter/*` routes |
| `studio_task_handlers.py` | `character_one`, `finalize`, `refine`, `restyle`, `spin`, … |
| `credit_wallet.py` | `character_generate_cost` |

## Hard rules

1. Image keys only for gen (`percfect-xai-key-silos`).
2. Multi-ref: max refs + +1 credit each — align UI cost with server.
3. Super accuracy is a separate flag on generate — don’t break the regular path.
4. Versions: restyle = new version, keep v1.
5. Legal: fan-art style only; not real people / not exact copyrighted characters (see legal copy).

## Related

- `percfect-arena` — put roster into scenes
- `percfect-studio-photos` — shared ref emoji / IMAGE_N patterns
- `percfect-character-mapping` / motion skills — when cards meet motion stage
- `percfect-frontend` — hero layout / card CSS
