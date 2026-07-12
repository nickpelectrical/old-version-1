# ACTIVE AGENTS + DEPLOY LOCK

**Live board.** Every agent updates this when they start/stop or take the deploy lock.

Template claims — copy under “Current claims”.

---

## How to claim a lane

```markdown
### YYYY-MM-DD HH:MM · Agent: <name> · Lane: <Photos|Characters|Arena|Motion|Frontend|Backend|Support|Homepage>
- Scope: <one sentence>
- Will touch: <files/globs>
- Branch: main | lane/...
- Deploy: NO
- Status: IN PROGRESS
```

## How to finish

```markdown
- Status: DONE
- Logbook: <entry title>
- Deploy: not requested | requested
```

## Deploy lock (only one at a time)

```markdown
### DEPLOY LOCK · YYYY-MM-DD HH:MM · Agent: <name> · Target: Render|Vercel
- Nick approved: yes
- What shipping: <lanes/commits>
- Status: UNLOCKED · smoke: pass · notes: sub/emb/pack POST 401 (auth), not 404
```

When smoke done:

```markdown
- Status: UNLOCKED · smoke: pass|fail · notes: …
```

---

## Current claims

### 2026-07-12 · Agent: Grok (Photos) · Lane: Photos
- Scope: Photos lane owner — product path, gen/batch/refs, live smoke
- Will touch: `templates/percfectstudios.html` (photos), `static/js/studio_jobs.js`, `app.py` generate-image/batch/ref helpers only, `studio_task_handlers.py` handle_image/handle_batch
- Branch: main
- Deploy: NO
- Status: PAUSED (Nick reassigned to trading cards)
- Smoke done (anon): product URLs 200 · task-handlers image+batch · key_count 15 · anon gen 401

### 2026-07-12 · Agent: Grok · Lane: Characters
- Scope: GTA V–style trading cards · P👑 · guys Power/Swag/Speed · girls Power/Style/Seduction
- Will touch: `templates/proto_trading_cards.html`, `app.py` (trading-card routes), `studio_task_handlers.py` `trading_card`, `studio_jobs.js` deadline only
- Branch: main
- Deploy: NO until Nick says + lock free
- Status: IN PROGRESS · code ready · needs push for live
- Smoke local: handler `trading_card` registered · Photos GTA chip still present live
- Does NOT touch: Photos product UI, Arena, Motion, Vanessa, homepage, chat/TTS keys

### 2026-07-12 · Agent: FrontStreet (Grok) · Lane: Frontend
- Scope: Buy-credits layout + remove public coupon listings from site
- Will touch: `templates/_offers_promo.html`, `buy_credits.html`, `index.html`, `percfect_studio_hub.html`
- Branch: main
- Deploy: UNLOCKED · smoke: pushed `d408a4a` · wait ~60s Render
- Status: IN PROGRESS (more tasks ok)
- Does NOT touch: keys, jobs, gen handlers, credit math

### DEPLOY LOCK · 2026-07-12 · Agent: FrontStreet · Target: Render
- Nick approved: yes (urgent buy-credits / public coupons off)
- What shipping: buy-credits layout + strip public promo codes
- Status: UNLOCKED · smoke: pushed origin main `d408a4a`

### DEPLOY LOCK · 2026-07-12 · Agent: Grok · Target: Render + Vercel
- Nick approved: yes ("just fix it")
- What shipping: buy-credits/Stripe subscribe rewrite + checkout harden + promo ladder sync
- Status: UNLOCKED · superseded by Threedom lock

### DEPLOY LOCK · 2026-07-12 · Agent: Grok · Target: Render + Vercel · Threedom
- Nick approved: yes ("push for Threedom")
- What shipping: GTA trading cards · P👑 logo · stats · trading_card handler · /proto/cards rewrite
- Status: UNLOCKED · smoke: trading_card live · logo 200 · cards 200 · Photos GTA chip ok
- Commits: Studio `cbe42ed` · homepage `06576d5`

### 2026-07-12 · Agent: Grok · Lane: Backend
- Scope: Fix buy-credits — subscribe 404 rewrite, coupons seed, checkout harden, layout
- Branch: main
- Deploy: shipped
- Status: DONE

### 2026-07-12 · Agent: Grok · Lane: Characters · Threedom
- Scope: Ship GTA V + concept + 3D animated trading cards for roster
- Deploy: shipped
- Status: DONE · logbook: Threedom GTA trading cards
- Test: https://percfectai.com/studios/trading-cards

---

---

## Recent (move old claims here when DONE)

_Empty._
