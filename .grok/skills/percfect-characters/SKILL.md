---
name: percfect-characters
description: >
  Percfect Characters hero page: roster, single-ref generate, Percfect Precision
  (picture of web seed), approve L/R/about-face pack, refine, outfit, spin, shop,
  baseball/trading-card presentation. Use when Nick says characters, roster,
  Precision, outfit, spin, trading cards, generate-one, or /percfect-characters.
---

# Percfect Characters (+ baseball / trading cards)

**Canonical handoff (full feature list + code):** `HANDOFFS/02_CHARACTERS.md`  
**As of:** 2026-07-12 — every Characters feature, Precision secret sauce, credits, jobs, tip copy.

## Product path

| Item | Truth |
|------|--------|
| Main URL | `/studios/percfectcharacter` |
| Template | **`templates/percfect_character.html`** |
| Profile | `char_profile_modal.html` + `character_profile.js` |
| Shop | `character_shop.html` |
| Cards proto | `proto_trading_cards.html` |
| Handoff | **`HANDOFFS/02_CHARACTERS.md`** |

## Hard rules (2026-07-12)

1. **One reference photo only** on Characters (not multi-ref like Photos).
2. **Percfect Precision (5 cr) — secret sauce:** prompt box → Google `a portrait of {text}` → first photo = **hidden seed** (never shown in UI) → gen with default character prompt + that photo only. Name never to xAI. Do not expose search details in user-facing UI.
3. **Square 1:1** finals; with refs never force API aspect (letterbox). No `CRITICAL` in prompts.
4. **Front gen:** facing forward / straightforward. **After Approve:** only left / right / about-face; ref = **approved front**.
5. User-facing **Outfit** (not “Version”) for restyle; internal `v1`/`v2` ok.
6. Image keys only (`percfect-xai-key-silos`).

## Jobs

`character_precision_seed` · `character_one` · `character_finalize` · `character_refine` · `character_restyle` · `character_split_version` · spin

## Related

- `HANDOFFS/02_CHARACTERS.md` — **full docs + code**
- `percfect-arena` · `percfect-studio-photos` (3 refs — different) · `percfect-frontend`
