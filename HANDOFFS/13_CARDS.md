# DAY HANDOFF — PERCFECT CARDS (Trading + Battle)

**As of:** 2026-08-15  
**Repo:** `/Users/nickperc/percfectstudios` · branch `main`  
**HEAD (approx):** `98e3295` / later — `git pull` first  
**Live:**  
- Trading Cards → https://percfectai.com/studios/trading-cards  
- Battle Cards → https://percfectai.com/studios/battle-cards  

---

## Agent split (Nick)

| Agent | Owns | Handoff |
|-------|------|---------|
| **Template Grok** (visual) | Themes, frames, HTML/CSS polish, logo chrome, “easy to see” layouts | **[13_CARDS_TEMPLATES.md](13_CARDS_TEMPLATES.md)** |
| **Coding Grok** (this lane) | Routes, compose, levels/XP, tickets, stats, schema, deploys, site health | **This file** |

**Rule:** Template agent does not “fix” site-wide 500s with random schema guesses without coding agent. Coding agent does not thrash theme art without Nick/template agent.

---

## Product loop (what Cards is)

```
Characters roster  →  Trading Card (front still + theme)  →  Battle Cards (tickets, not credits)
Official catalog  →  Card Shop (free starters + paid premium)  →  own / flex / battle
```

- **Arena stays untouched** for the normal credits video path.  
- Battle fights use **tickets**, not picture/video credits.  
- No customer “GTA” branding.  
- **Official logo** = crowned P (Nick art).

### Quality bar (Nick lock)

| Fast | Not cheap |
|------|-----------|
| Drop Nick face → chrome stamps in code | No spam-gen official shop faces |
| Catalog stats + serial auto-apply | Art people would **spend money** to own |
| Free Cidy + Snow White to advertise | Paid set stays special |

**Pipeline:** Nick makes the image → drop `static/assets/cards/premium/{id}.png` → site stamps name / `03` serial / 4 bars / logo. Stats live in `official_catalog.json` (can exceed 0–50 when Nick locked high Beauty etc.).

### Face chrome (locked 2026-08-15)

| Do | Don't |
|----|--------|
| Printed name strip + bottom stats plate (part of card) | Floating yellow stickers / protruding badges |
| Short serial `03` | "Nº 0003 / 500" on face |
| Holographic foil for rare+ | The word **Rare** on the card |
| Crowned-P logo stamp | Level / "Lv 1" on face |
| Front still on theme | 360 spin as card art |

**Ad track:** `static/assets/audio/perfect_ai_hero_cards.mp3` — *Perfect AI · Hero Cards* — play bar on Card Studio + Card Shop (tap to play; browsers block autoplay).

---

## Locked UI / art decisions

### Front
| Spot | Content |
|------|---------|
| Top-left | **Name** (+ tagline/series) |
| Bottom-left | **4 stats** (always) |
| Bottom-right | **Crowned-P logo** stamp |
| Top-right | Serial `Nº XXX / edition` |
| Art | **One front-view still** on theme scene under frame |
| Motion | **Whole card auto-spins** (CSS) — **not** 360 video gen |

**Stats keys**  
- Men: Attack · Defence · Speed · Swag  
- Women: Attack · Defence · Beauty · Seduction  

### Back (Snap Flip)
- **No theme / princess scene**  
- **4 secret abilities** + empty **5th** slot (“coming”)  
- Owner-only; locked until card level unlocks them  
- Dark “secrets” chrome  

### Explicitly NOT product (for now)
- Save spin / AI 360 as the card art path  
- Green-screen / white-key as the long-term fix for princess walls (Nick: proper video at Characters build later)  
- Stats on the back  

---

## Absolute paths (open these)

| What | Path |
|------|------|
| Trading Cards UI | `/Users/nickperc/percfectstudios/templates/trading_cards.html` |
| Battle Cards UI | `/Users/nickperc/percfectstudios/templates/battle_cards.html` |
| Routes + compose + levels | `/Users/nickperc/percfectstudios/app.py` (search `trading-cards`, `battle-cards`, `character_card_`, `_compose_trading_card`) |
| Battle complete / XP | `/Users/nickperc/percfectstudios/studio_task_handlers.py` → `handle_arena` (`source == battle_cards`) |
| Ticket constants | `/Users/nickperc/percfectstudios/credit_wallet.py` (`BATTLE_TICKET_*`, `DAILY_FREE_TICKETS`, `CREDITS_PER_TICKET`) |
| Schema | `/Users/nickperc/percfectstudios/supabase_schema.sql` |
| Themes | `/Users/nickperc/percfectstudios/static/assets/cards/themes/` |
| Theme manifest | `/Users/nickperc/percfectstudios/static/assets/cards/themes/manifest.json` |
| Logo (official) | `/Users/nickperc/percfectstudios/static/assets/brand/percfect_logo_crowned_p.png` |
| Logo full res | `/Users/nickperc/percfectstudios/static/assets/brand/percfect_p_crown_full.jpg` |

```bash
cd /Users/nickperc/percfectstudios && git pull origin main
open templates/trading_cards.html
open HANDOFFS/13_CARDS.md
open HANDOFFS/13_CARDS_TEMPLATES.md
```

---

## Routes / API (coding)

| Method | Path | Notes |
|--------|------|--------|
| GET | `/studios/card-shop` | Official shop (also `/studios/cards-shop`, `/shop/cards`) |
| GET | `/api/card-shop` | Listings + owned |
| POST | `/api/card-shop/claim` | Free claim or credits buy · needs `users.card_deck` |
| GET | `/studios/trading-cards` | Studio page |
| POST | `/studios/trading-cards/export-static` | Save still card · ~2 cr (0 admin) |
| POST | `/studios/trading-cards/export-spin` | Legacy; UI path off — product is still + CSS spin |
| GET | `/studios/battle-cards` | Battle page |
| POST | `/studios/battle-cards/generate` | Tickets; enqueues arena job `source=battle_cards` |
| POST | `/studios/battle-cards/buy-tickets` | Credits → tickets |
| GET | `/studios/percfectcharacter/characters` | Roster JSON includes `card_level`, `card_xp`, `card_abilities` |

**Compose:** `_compose_trading_card_image` — scene → character still → frame → chrome. Logo path: `TRADING_CARD_LOGO_PATH`.  
**Stats:** `character_card_stats` / `_trading_card_stats_for_gender` (deterministic seed).  
**Levels:** `character_card_progress`, `_card_abilities_catalog`, `_award_card_xp`, `CARD_LEVEL_XP = (0, 40, 120, 280)`.  
**Abilities:** Lv1 First Strike · Lv2 Iron Guard · Lv3 Momentum · Lv4 Siren/Overdrive Finale.

**Battle tickets (product)**  
- Entry: 6s=5 · 10s=7 · 15s=15  
- Win: 6s=7 · 10s=10 · 15s=15  
- Daily free: 2 on sign-in / activity  
- Buy: credits per ticket (see `CREDITS_PER_TICKET`)  
- Modes: Human (2 cards) · AI (1 card)  
- Admin: no ticket/credit charge  

**Critical bug history:** Selecting `users.tickets` in `reset_daily_if_needed` **500’d all logged-in pages** until columns existed. Fixed to not require tickets columns (`df88d80`). Still apply schema so tickets/levels persist.

---

## Supabase (must run if not applied)

```sql
alter table users add column if not exists tickets int default 0;
alter table users add column if not exists tickets_daily_at date;
alter table characters add column if not exists card_level int default 1;
alter table characters add column if not exists card_xp int default 0;
```

Without these: tickets/XP may no-op or fail soft; site should still load after `df88d80`.

```sql
alter table users add column if not exists card_deck jsonb default '[]';
```

Shop ownership needs `card_deck`. Claim still returns ok if column missing (soft fail message).

---

## Themes (UI priority)

`princess` · `dc` · `marvel` · `villain` · `nintendo` · `got` · `vintage`  

Each folder ideally: `scene.jpg` + `frame.svg` (+ `theme.json`).  
Nick wants **better backgrounds** — template Grok replaces scenes.

---

## What’s shipped (recent)

| Commit area | What |
|-------------|------|
| Levels 1–4 + abilities | XP from battles, unlock UI |
| Tickets economy | Entry/win, daily free, buy with credits, Human/AI |
| Logo + serial | Official Nº + crowned P |
| Front chrome | Name TL · stats BL · logo BR |
| Flip back | Abilities only + 5th empty |
| Front still + auto spin | No 360 gen on cards |
| Site fix | Logged-in 500 from missing tickets select |

---

## Open / next (coding Grok)

1. Confirm Nick ran Supabase alters (tickets + card_level/xp).  
2. **Stats scale:** Nick wanted base stats **0–50 fixed**, level as separate combat tier (not fully landed if still 60–99).  
3. **Levels from wins** (matches won + trophies on back) vs pure XP — product evolving; implement when Nick locks numbers.  
4. Keep static export layout matched to live UI chrome.  
5. Do not block on theme art — template Grok owns scenes.

## Open / next (template Grok)

See **[13_CARDS_TEMPLATES.md](13_CARDS_TEMPLATES.md)** — scenes, frames, mobile chrome, theme preview strip.

---

## Do not touch

- Arena credit video product path  
- Character gen prompts without Nick  
- Image key silos (never mix chat/TTS/image keys)  
- Force-push main  

---

## Paste blurb (any agent)

> Read `HANDOFFS/13_CARDS.md` and if visual-only `HANDOFFS/13_CARDS_TEMPLATES.md`. Pull main. Cards = front still + theme + 4 stats + crowned-P logo; CSS card auto-spin; flip = 4 secret abilities + empty 5th. Battle = tickets not credits. Apply Supabase tickets/card_level columns if missing. Template Grok = art/HTML; Coding Grok = logic/API.

---

## Change log (append when you ship)

- **2026-08-15** — Coding Grok: master Cards handoff written; templates lane split; crowned-P logo installed; front still + auto spin; site tickets select fix.
- **2026-08-15 (later)** — Card Shop live at `/studios/card-shop` (free Cidy + Snow White; paid official catalog). Chat2 premium scenes + frames. Official catalog JSON. Nick art is premium (not spam gens); pipeline stamps chrome/stats. Elsa/Jasmine/etc. locked in `cards_official_catalog.json`. Pride: Chat2 backgrounds are excellent.
- **2026-08-15 (premium pipeline)** — Drop-in art path `static/assets/cards/premium/{id}.png` auto-wires shop faces. Short serial `03` on face. Stat bars + catalog stats in Card Studio. Hub Card Shop tile. Quality bar: fast assemble, never cheap pack energy.
- **2026-08-15 (print chrome + anthem)** — No Lv / no “Rare” text / no 360 on face; rare = holo foil. Name+stats printed into card (silver ink, not carnival yellow). Ad song *Perfect AI · Hero Cards* at `/static/assets/audio/perfect_ai_hero_cards.mp3` with play bar on studio + shop.

## 2026-08-15 — Phase 1 hero card entry
- Characters: Build your hero card CTA after pack save
- Cards: ?char= messaging
- **2026-08-15 (15 shop cards)** — Catalog expanded to 15. Full draft faces for princess line + free Cidy/Snow White. Villain men + Aurora use theme+chrome placeholders (HERO FACE SOON) until Nick art. Shop image_url points at drafts/{id}_draft.png.
- **2026-08-15 (TCG layout)** — Nick locked GoT-style hero cards as visual target (refs in static/assets/cards/refs/). All 15 shop drafts rebuilt: series banner · portrait window · gold name plate · 4 stat chips · logo footer. Layout doc: static/assets/cards/templates/tcg_layout.md.
- **2026-08-15 (holo+fire)** — Full-bleed shop faces: hologram border, title top, N##, stacked Attack/Defence bars, big P. Studio: flames pop off card for Very Rare. 27 catalog cards rebuilt.
