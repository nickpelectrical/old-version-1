# DAY HANDOFF — CHARACTERS + BASEBALL CARDS ONLY

**You own:** Characters hero page, roster, generate/refine/restyle/spin, character shop, **baseball/trading card presentation**.  
**You do NOT own:** Photos studio, Arena scenes, Motion analyzer, homepage, support chat (except if profile text needs a field).

---

## Read

1. `AI_START_HERE.md` + key MAP in `AI_LOGBOOK.md`
2. This file
3. Skill: `/percfect-characters` (when present) · image keys: `/percfect-xai-key-silos`

---

## Product path

| Item | Truth |
|------|--------|
| Main URL | `/studios/percfectcharacter` |
| Template | **`templates/percfect_character.html`** |
| Profile | `templates/partials/char_profile_modal.html` + `static/js/character_profile.js` |
| Shop | `templates/character_shop.html` |
| Trading cards prototype | **`templates/proto_trading_cards.html`** (route `proto_trading_cards`) |
| Mock (not primary) | `characters_live.html` |

## Nick’s product direction — baseball cards

- Characters on the **hero/roster should feel like baseball trading cards**, not only flat tiles.
- Prototype already has: drag/flip, **front art + name**, **back = description + 3 abilities**.
- **Job for a Characters day:** evolve prototype into the real Characters hero/roster when Nick asks for cards — don’t delete the prototype; ship from it.
- Legal: fan-art style only; not real people / not exact copyrighted IPs.

## Generate pipeline (your backend touch surface)

| Route area | Handlers / notes |
|------------|------------------|
| `/studios/percfectcharacter/generate-one` | `character_one` |
| finalize / refine / restyle / split-version / spin | matching `studio_task_handlers` kinds |
| Credits | Unified wallet; `character_generate_cost` in `credit_wallet.py` |
| Refs | Same 📸 / `<IMAGE_N>` idea as Photos |

## Your files (prefer stay here)

- `templates/percfect_character.html`
- `templates/proto_trading_cards.html`
- `templates/partials/char_profile_modal.html`
- `static/js/character_profile.js`
- `templates/character_shop.html`
- `app.py` — **only** `/studios/percfectcharacter/*` routes you need
- `studio_task_handlers.py` — character_* / spin only

## Do

- Hero UX, roster, cards, profile abilities (3), generate costs UI, versions (keep v1 on restyle)
- Align UI credit numbers with server

## Do NOT

- Redesign Arena or Photos “while you’re here”
- Mix API keys
- Break library sidebar / Vanessa FAB positions without Nick asking (frontend day)

## Done checklist

- [ ] Characters-only (or cards-only) scope
- [ ] Logbook entry
- [ ] Nick can test `/studios/percfectcharacter` (+ cards route if relevant)
