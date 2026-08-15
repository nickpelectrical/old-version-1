---
name: remove-card-bg
description: >
  Remove white/solid backgrounds from character stills and composite them onto
  Percfect trading-card theme scenes (printed chrome: name, short serial, 4 stats,
  crowned-P logo). Prefer site flood-fill white-key for pure white BGs; use rembg
  when available for complex scenes. Use when Nick says remove background, cutout,
  key out white, put character on card theme, card draft, bg remove, or runs
  /remove-card-bg.
---

# Remove card background → theme composite

## Product rules (always)

- **Front still only** — never 360 video as card art.
- **No “Rare” text** on face — rare = holographic foil look.
- **No “Lv 1”** on face — progress lives in battle/abilities only.
- Chrome is **printed into** the card (name strip, stats plate, serial, logo) — not floating stickers.
- Prefer **Nick premium faces** for shop; this skill is for drafts + user roster stills.

## Tools (pick first that works)

1. **Site white-key** (pure/near-white BG, border-connected):
   - `app.py` → `_key_out_white(im, thresh=32|42)` already used by `_compose_trading_card_image` / arena composite.
2. **rembg** (complex BG / shower scenes):
   ```bash
   python3 -m pip install --user rembg onnxruntime
   # or CLI once on PATH:
   rembg i input.jpg cutout.png
   ```
3. Script (this skill):
   ```bash
   /usr/bin/python3 .grok/skills/remove-card-bg/scripts/card_cutout.py \
     --src /path/to/char.jpg \
     --theme princess \
     --name "ELSA" \
     --id elsa \
     --out static/assets/cards/drafts/elsa_draft.png
   ```

## Drop paths

| What | Path |
|------|------|
| Cutouts (alpha PNG) | `static/assets/cards/cutouts/{id}.png` |
| Draft full cards | `static/assets/cards/drafts/{id}_draft.png` |
| Shop premium faces | `static/assets/cards/premium/{id}.png` → auto-lists in Card Shop |
| Themes | `static/assets/cards/themes/{key}/scene.jpg` |
| Catalog stats | `static/assets/cards/catalog/official_catalog.json` |

## Workflow for ~10 first drafts

1. Source portraits: `~/known_characters/{name}/` or roster stills (front view preferred).
2. Key BG → cutout PNG in `cutouts/`.
3. Composite onto catalog `theme_key` scene + stamp short serial + 4 stats + logo (or open Card Studio and save).
4. Copy best faces to `premium/{id}.png` so `/studios/card-shop` lists them.
5. Do **not** mass spam-gen official shop art.

## Related

- `HANDOFFS/13_CARDS.md` — product lock
- Card Studio: `/studios/trading-cards`
- Card Shop: `/studios/card-shop`
- Ad track: `/static/assets/audio/perfect_ai_hero_cards.mp3`
