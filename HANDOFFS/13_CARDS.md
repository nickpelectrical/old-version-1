# DAY HANDOFF — PERCFECT CARDS (Trading + Battle)
**As of:** 2026-08-17 (night session updates)
**Repo:** `/Users/nickperc/percfectstudios` · branch `main`
**HEAD:** pull first
**Live:**
- Trading Cards → https://percfectai.com/studios/trading-cards
- Battle Cards → https://percfectai.com/studios/battle-cards
- Home / Studio hub → https://percfectai.com/

---

## Agent Split (Nick)

| Agent | Owns | Handoff |
|-------|------|---------|
| **Template Grok** (visual) | Themes, frames, HTML/CSS polish, logo chrome, “easy to see” layouts, scene art | **13_CARDS_TEMPLATES.md** |
| **Coding Grok** (this lane) | Routes, compose, levels/XP, tickets, stats, schema, packs, serial logic, deploys, site health | **This file** |

**Rule:** Template agent does not “fix” site-wide 500s with random schema guesses. Coding agent does not thrash theme art without Nick/template agent.

---

## Product Loop

```
Characters roster → Trading Card (front still + theme) → Battle Cards (tickets, not credits)
```

- Arena stays untouched for the normal credits video path.
- Battle fights use **tickets**, not picture/video credits.
- No customer “GTA” branding.
- **Official logo** = crowned P (Nick art) at `static/assets/brand/percfect_logo_crowned_p.png`.

---

## Locked UI / Art Decisions

### Front
| Spot | Content |
|------|---------|
| Top-left | **Name** (+ optional tagline/series) |
| Top-right | **Card number** (e.g. `07` or `7` — no leading zeros forced, no /500) |
| Bottom-left | **4 stats** (always) |
| Bottom-right | **Crowned-P logo** + **tiny serial** directly under it |
| Art | **One front-view still** on theme scene under frame |
| Motion | **Whole card auto-spins** (CSS) — **not** 360 video gen |

### Serial Format (tiny print under logo)
`Rarity + Theme + Number`

- **Rarity:** R = Regular · S = Silver · G = Gold
- **Theme:** V = Villain · P = Princess · D = DC · M = Marvel · N = Nintendo · G = GOT · I = Vintage (etc.)
- **Number:** sequential card number

Examples: `RV07` · `SV12` · `GP03`

### Stats Keys
- **Men:** Attack · Defence · Speed · Swag
- **Women:** Attack · Defence · Beauty · Seduction
- **Villains:** Attack · Defence · Deviousness · Swag (**Swag last**)

**Base range locked:** 0–50 fixed. Level is a separate combat tier (not baked into the number).

### Back (Snap Flip)
- **No theme / princess scene**
- **4 secret abilities** + empty **5th** slot (“coming”)
- **Trophies / wins** count (card carries history)
- Owner-only; locked until card level unlocks them
- Dark “secrets” chrome

### Explicitly NOT product (for now)
- Save spin / AI 360 as the card art path
- Green-screen / white-key as long-term fix for princess walls
- Stats on the back
- Full /500 edition text on front

---

## Absolute Paths (open these)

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
| GET | `/studios/trading-cards` | Studio page |
| POST | `/studios/trading-cards/export-static` | Save still card · ~2 cr (0 admin) |
| POST | `/studios/trading-cards/export-spin` | Legacy; UI path off — product is still + CSS spin |
| GET | `/studios/battle-cards` | Battle page |
| POST | `/studios/battle-cards/generate` | Tickets; enqueues arena job `source=battle_cards` |
| POST | `/studios/battle-cards/buy-tickets` | Credits → tickets |
| GET | `/studios/percfectcharacter/characters` | Roster JSON includes `card_level`, `card_xp`, `card_abilities`, `card_trophies` |

**Compose:** `_compose_trading_card_image` — scene → character still → frame → chrome. Logo path: `TRADING_CARD_LOGO_PATH`.

**Stats:** `character_card_stats` / `_trading_card_stats_for_gender` (deterministic seed). Villain branch uses Deviousness.

**Levels:** `character_card_progress`, `_card_abilities_catalog`, `_award_card_xp`, `CARD_LEVEL_XP = (0, 40, 120, 280)`.

**Abilities:** Lv1 First Strike · Lv2 Iron Guard · Lv3 Momentum · Lv4 Siren/Overdrive Finale (owner-only until unlocked).

**Battle tickets (product)**
- Entry: 6s=5 · 10s=7 · 15s=15
- Win: 6s=7 · 10s=10 · 15s=15
- Daily free: 2 on sign-in / activity
- Buy: credits per ticket (see `CREDITS_PER_TICKET`)
- Modes: Human (2 cards) · AI (1 card) · **3-card teams (new)** — player picks 3, order is **randomized** at battle start
- Admin: no ticket/credit charge

**Critical bug history:** Selecting `users.tickets` in `reset_daily_if_needed` **500’d all logged-in pages** until columns existed. Fixed to not require tickets columns (`df88d80`). Still apply schema so tickets/levels/trophies persist.

---

## Supabase (must run if not applied)

```sql
alter table users add column if not exists tickets int default 0;
alter table users add column if not exists tickets_daily_at date;
alter table characters add column if not exists card_level int default 1;
alter table characters add column if not exists card_xp int default 0;
alter table characters add column if not exists card_trophies int default 0;
alter table characters add column if not exists card_abilities jsonb;
-- future: serial, rarity, public_key_sig, customization jsonb
```

Without these: tickets/XP/trophies may no-op or fail soft; site should still load after the select fix.

---

## Themes (UI priority)
`princess` · `dc` · `marvel` · `villain` · `nintendo` · `got` · `vintage`

Each folder ideally: `scene.jpg` + `frame.svg` (+ `theme.json`).

Nick wants **better backgrounds** — template Grok replaces scenes.

---

## Packs & Drop Economy (new)

| Pack | Size | Guaranteed Rares |
|------|------|------------------|
| 5-card | 5 | 1–2 (Silver or Gold hologram) |
| 10-card | 10 | 2–5 (Silver or Gold hologram) |

- First official drop of 20 cards: **3–5 rares** total.
- Real-money packs + credit wallet single saves already sketched on live UI.
- Stripe packs coming.

---

## Authenticity / Verification (new)

- Public/private key system for card authenticity (NFT-style verification).
- Nick has public key already generated and verified.
- Each card signed with private key; public key used to verify on lookup or transfer.
- Serial + signature make the card “official.”

---

## Trading & Card History

- XP, level, trophies, and abilities **travel with the card** on trade.
- Optional: owner can **reset** a card to level 1 and **transfer** its XP to another card (collector mode). History/trophies can be preserved for display.

---

## Level-Up Customization (future — do not build yet)

- Every level unlocks **one** limited customization from a dropdown.
- **Guys:** signature weapon (sword, staff, gauntlet, etc.).
- **Girls:** jewelry (name necklace), outfit color, hair/eye tone.
- Keep options tight so rarity is not destroyed.

---

## Player-Made / Self Cards (future — hold)

- Customer can buy a card of themselves.
- Baseline stats: **50 across the board**.
- Optional paid boosts (credits or real money) with hard caps.
- Physical stamp + Nick signature on purchase = real collectible.
- Not in current sprint.

---

## What’s Shipped (recent)

| Area | Status |
|------|--------|
| Levels 1–4 + abilities | XP from battles, unlock UI |
| Tickets economy | Entry/win, daily free, buy with credits, Human/AI |
| Logo + serial | Official Nº + crowned P |
| Front chrome | Name TL · stats BL · logo BR |
| Flip back | Abilities only + 5th empty |
| Front still + auto spin | No 360 gen on cards |
| Site fix | Logged-in 500 from missing tickets select |
| Live pages | Trading + Battle both load with correct chrome and ticket copy |

---

## Open / Next (Coding Grok)

1. Confirm Nick ran all Supabase alters (tickets + card_level/xp + trophies + abilities).
2. **Stats scale:** force base 0–50 fixed (level stays pure combat tier).
3. Wire **3-card random order** battle mode.
4. Implement **serial generator** (Rarity + Theme + sequential number) + tiny print under logo.
5. Pack drop logic (5-card 1–2 rares, 10-card 2–5 rares).
6. Public-key signing + verification path.
7. Trophies column + carry on trade + optional XP reset/transfer.
8. Keep static export layout matched to live UI chrome.
9. Do not block on theme art — template Grok owns scenes.

## Open / Next (Template Grok)
See **13_CARDS_TEMPLATES.md** — scenes, frames, mobile chrome, theme preview strip, better backgrounds.

---

## Do Not Touch
- Arena credit video product path
- Character gen prompts without Nick
- Image key silos (never mix chat/TTS/image keys)
- Force-push main
- Building full customization or self-card flows yet

---

## Paste Blurb (any agent)

> Read `HANDOFFS/13_CARDS.md` and if visual-only `HANDOFFS/13_CARDS_TEMPLATES.md`. Pull main.  
> Cards = front still + theme + 4 stats + crowned-P logo + tiny serial under logo; CSS card auto-spin; flip = 4 secret abilities + empty 5th + trophies.  
> Battle = tickets not credits. Villain stats = Attack/Defence/Deviousness/Swag.  
> 3-card mode = random order. Packs: 5-card 1–2 rares, 10-card 2–5 rares.  
> Apply Supabase tickets/card_level/xp/trophies if missing.  
> Public key verification coming. Template Grok = art/HTML; Coding Grok = logic/API.

---

## Change Log (append when you ship)

- **2026-08-15** — Coding Grok: master Cards handoff written; templates lane split; crowned-P logo installed; front still + auto spin; site tickets select fix.
- **2026-08-17** — Night session: serial format locked (Rarity+Theme+Number, no /500); villain stats = Attack/Defence/Deviousness/Swag; 3-card random order mode; pack rarity rules; public-key authenticity; trophies + XP transfer rules; level-up customization + self-cards marked future; full handoff rewrite.

- **2026-08-18** — Coding Grok: synced this handoff from princessdownloads; fire goo→clip-path flames; logo serial RV07; stats 0–50 + villain Deviousness.
