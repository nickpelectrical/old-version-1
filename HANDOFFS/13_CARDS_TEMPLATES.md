# Percfect Cards — TEMPLATE handoff (visual Grok)

**For:** A different Grok whose job is **templates only** — look, layout art, theme scenes, frames, chrome polish.  
**Not for:** Backend, tickets, Supabase schema, battle economy, site deploys (that stays with the **coding Grok**).

**Master product handoff (both lanes):** **[13_CARDS.md](13_CARDS.md)** — read that first for product + paths.

**Date:** 2026-08-15  
**Repo:** `percfectstudios` · branch `main`  
**Live:** https://percfectai.com/studios/trading-cards · https://percfectai.com/studios/battle-cards  

**Nick’s split:**  
- **Template Grok** → make things easy to *see* (HTML/CSS, theme images, frames, logo placement polish).  
- **Coding Grok** → logic, APIs, levels, tickets, stats math, saves, site health.

---

## Product (locked decisions)

### Front of card
| Spot | Content |
|------|---------|
| **Top-left** | Character **name** (+ small series/tagline under it) |
| **Bottom-left** | **4 stats** always (men: Attack · Defence · Speed · Swag · women: Attack · Defence · Beauty · Seduction) |
| **Bottom-right** | **Official logo** — crowned P (new art) |
| **Top-right** | Official serial `Nº XXX / edition` |
| **Art** | **One front-view still** on theme scene under border — **no 360 video generation** |
| **Motion** | Whole **card** auto-spins (CSS idle) — not character 360 gen |

### Back of card (Snap Flip)
- **No princess / theme scene** on the back.
- **Owner-only secret abilities** only: **4 slots** + empty **5th** “coming” slot.
- Abilities unlock by **level 1–4** (level system is coding Grok; you just show locked/unlocked UI).
- Dark/secret look — not a second copy of the front background.

### Do NOT
- Re-enable “Save spin · 5 cr” 360 video as the main path (product = front still + auto card spin).
- Put stats on the back.
- Green-screen / white-key princess 360 as the long-term art plan (Nick will fix plates at Characters build later).
- Touch Arena credits video path.
- Customer-facing “GTA” branding.

---

## Files you own (templates / static)

| Path | Role |
|------|------|
| `templates/trading_cards.html` | **Main Cards studio UI** — flip, chrome, themes chips, roster, save button labels |
| `templates/battle_cards.html` | Battle pick UI (lighter polish) |
| `static/assets/cards/themes/**` | Theme `scene.jpg` + `frame.svg` + optional `theme.json` |
| `static/assets/cards/themes/manifest.json` | Theme catalog |
| `static/assets/brand/percfect_logo_crowned_p.png` | **New** crowned-P logo (Nick) — bottom-right stamp |
| `static/assets/brand/percfect_p_crown.jpg` | Same mark (jpg sizes) |
| `static/assets/brand/logo-cut.png` / `logo-180.png` / `favicon-64.png` | Derived sizes |

**Coding Grok still owns:** `app.py` compose (`_compose_trading_card_image`), export routes, stats roll, levels/XP, tickets — coordinate if layout export must match UI.

---

## Theme folders (franchise scenes)

Under `static/assets/cards/themes/<key>/`:

- **Priority keys in UI:** `princess`, `dc`, `marvel`, `villain`, `nintendo`, `got`, `vintage`
- Typical files: `scene.jpg` (full-bleed art), `frame.svg` (border over art), `theme.json`
- Nick **does not love current backgrounds** — replace `scene.jpg` with better art when ready. Keep frame chrome readable.

Also present (older/extra): arena, beach, castle, classic, collector, colosseum, dark, enchantress, forest, hero, legend, loading, mythic, neon, neon_city, royal, …

---

## Logo

- Official mark: **stone/cracked white P + gold crown + paint splatter + ™**
- File: `static/assets/brand/percfect_logo_crowned_p.png`
- Cards: **round stamp, bottom-right**
- Cache-bust in HTML when you swap art: `?v=crowned-p2` etc.

---

## UI behavior already in `trading_cards.html` (don’t break)

- Layers front: theme-bg → still portrait → frame → name / serial / stats / logo  
- CSS class `is-auto-spin` on `.card` for idle showcase  
- Snap Flip → back abilities  
- **Save card** (static) only as primary; spin export hidden/off  
- Stats placement: always front (no “stats on back” toggle)

---

## What template Grok should do next (suggested)

1. **Polish front chrome** so name / stats / logo / serial never collide on mobile.  
2. **Replace weak theme `scene.jpg`s** (especially princess) with stronger art Nick likes.  
3. **Frame SVGs** that read as real TCG borders (DC/Marvel/Princess/GoT/etc.) without covering face.  
4. **Back layout** denser: 4 ability cards + clear empty 5th; no wasted empty “desc” blocks.  
5. Optional: **preview strip** of all themes at once so Nick can *see* them easily (that’s why this handoff exists).  
6. Match static export look only if you coordinate with coding Grok (PIL compose in `app.py`).

---

## Out of scope (coding Grok)

- `users.tickets` / `tickets_daily_at` Supabase columns  
- `characters.card_level` / `card_xp`  
- Battle ticket costs, AI opponent, XP awards  
- Site 500 fixes, Render deploy  
- Stats 0–50 vs level tier combat math (product still evolving)

**Schema Nick may still need (coding Grok reminds):**
```sql
alter table users add column if not exists tickets int default 0;
alter table users add column if not exists tickets_daily_at date;
alter table characters add column if not exists card_level int default 1;
alter table characters add column if not exists card_xp int default 0;
```

---

## Recent commits (context)

- `d2b6b8a` Battle Cards crowned-P mark  
- `1720d2c` Brand crowned-P install  
- `d89ada2` Front still + auto card spin, no 360 gen  
- `2e32a86` Name TL · stats BL · logo BR  
- `8edc677` Front 4 stats · flip abilities only  
- `df88d80` Logged-in site fix (missing tickets columns)

---

## How to start (template Grok)

```bash
cd ~/percfectstudios
git pull origin main
# Open templates/trading_cards.html
# Preview: hard-refresh https://percfectai.com/studios/trading-cards after push
# Or local Flask if you have env; static CSS/HTML edits show after deploy
```

**Definition of done for a template pass:** Nick can open Trading Cards, see clear name/stats/logo, flip to abilities, and *see* theme choices without digging code.

---

## Message for Nick to paste to template Grok

> Read `HANDOFFS/13_CARDS_TEMPLATES.md`. You own **visual templates only** (trading_cards.html, theme scenes/frames, logo chrome). Coding Grok owns APIs/levels/tickets. Front: name top-left, 4 stats bottom-left, crowned-P logo bottom-right, front-view still + auto card spin. Back: 4 secret abilities + 5th empty slot, no scene. Make the themes easy to see and pretty. Don’t re-enable 360 gen.
