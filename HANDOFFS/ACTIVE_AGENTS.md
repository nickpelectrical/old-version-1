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
- Status: LOCKED
```

When smoke done:

```markdown
- Status: UNLOCKED · smoke: pass|fail · notes: …
```

---

## Current claims

### DEPLOY LOCK · 2026-07-12 · Agent: FrontStreet · Target: Render
- Nick approved: yes (urgent buy-credits / public coupons off)
- What shipping: buy-credits layout + strip public promo codes
- Status: LOCKED

### 2026-07-12 · Agent: FrontStreet (Grok) · Lane: Frontend
- Scope: Buy-credits layout + remove public coupon listings from site
- Will touch: `templates/_offers_promo.html`, `buy_credits.html`, `index.html`, `percfect_studio_hub.html`
- Branch: main
- Deploy: LOCKED (this ship)
- Status: IN PROGRESS → shipping
- Does NOT touch: keys, jobs, gen handlers, credit math

### 2026-07-12 · Agent: Grok · Lane: Backend
- Scope: Backend day — equipped full skill; await Nick task for app code
- Will touch: `app.py`, `xai_keys.py`, `studio_jobs*`, `studio_task_handlers.py`, `credit_wallet.py` (as needed); skills under `.grok/skills/percfect-backend/`
- Branch: main
- Deploy: NO
- Status: IN PROGRESS
- Equipped: expanded `percfect-backend` + key-silos + supabase/test on call

---

---

## Recent (move old claims here when DONE)

_Empty._
