---
name: percfect-characters
description: >
  Percfect Characters hero page: roster, single-ref generate, Percfect Precision
  (picture of web seed), approve L/R/about-face pack, refine, outfit, spin, shop,
  baseball/trading-card presentation. Use when Nick says characters, roster,
  Precision, outfit, spin, trading cards, generate-one, or /percfect-characters.
---

# Percfect Characters (+ baseball / trading cards)

**Canonical handoff (read first):** `HANDOFFS/02_CHARACTERS.md`  
**As of:** 2026-07-12 — full feature list, change log, and code patterns live there.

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
2. **Percfect Precision (5 cr):** user types e.g. `super Mario` → Google only: `a portrait of super Mario` → first result = ref in slot → auto-gen with **normal one-ref character prompt, photo only**. **Never** send the typed name to xAI (named chars get warped/blocked). Prompt box is search-only on this path.
3. **Square 1:1** finals; with refs never force API aspect (letterbox). No `CRITICAL` in prompts.
4. **Front gen:** facing forward / straightforward. **After Approve:** only left / right / about-face; ref = **approved front**.
5. User-facing **Outfit** (not “Version”) for restyle; internal `v1`/`v2` ok.
6. Image keys only (`percfect-xai-key-silos`).

## Jobs

`character_precision_seed` · `character_one` · `character_finalize` · `character_refine` · `character_restyle` · `character_split_version` · spin

## Related

- `HANDOFFS/02_CHARACTERS.md` — **full docs + code**
- `percfect-arena` · `percfect-studio-photos` (3 refs — different) · `percfect-frontend`
