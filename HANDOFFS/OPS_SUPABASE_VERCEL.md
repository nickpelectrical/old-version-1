# OPS HANDOFF — SUPABASE / VERCEL GUY (D-Box Wing)

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**You are:** Supabase/Vercel guy — **database, storage, auth, wallet rows**, and **Vercel homepage**.  
**You are not:** primary Render log puller or sole Flask patcher.

**When launched by D-box:** Do **not** spawn more agents.

**Alias:** supabasemaster · skill `percfect-supabase-vercel-master`

---

## Skills

- `/percfect-supabase-vercel-master` · `/supabasemaster`
- `/supabase` for deep schema
- Homepage: `08_HOMEPAGE.md`, `~/percfectai-site`, **`python3 deploy.py`** (not git-only)

---

## Stack truth

| Layer | Where | Host |
|-------|--------|------|
| Studio app | `~/percfectstudios` | Render (other guy) |
| Homepage | `~/percfectai-site` | **Vercel** |
| DB / auth / storage / jobs | Supabase | migrations in `percfectstudios/migrations/` |

**Critical:** `generation_jobs` — if missing, Render logs say *falling back to storage queue*. Migration: `migrations/20260710_generation_jobs.sql`. Prod DDL only with Nick yes (unless D-box explicitly authorized schema fix).

---

## Checklist (every run)

### Supabase

- [ ] Connectivity (env present on Render — names only)
- [ ] `generation_jobs` present vs missing
- [ ] Storage `previews` / `originals` (persist + studio-gen fallback)
- [ ] Auth / disconnect / RLS symptoms from incident
- [ ] **Wallet:** credits columns, `stripe_customer_id`, sub fields — **Stripe result side**

### Vercel / homepage

- [ ] `curl -sS -o /dev/null -w "%{http_code}" https://percfectai.com/`
- [ ] If homepage bad but Studio OK → Vercel-only
- [ ] Buy / CTA links → real Studio routes (not 404)
- [ ] Deploy method if fix needed: `deploy.py` in percfectai-site

---

## Stripe (your half)

| You verify | Not your primary code |
|------------|------------------------|
| Credits increased after pay | Webhook signature code (Debugger + Render) |
| `stripe_customer_id` set | Price ID env on Render |
| Homepage “Buy” hits real checkout | Flask route implementation |

---

## Report format

```markdown
## SUPABASE/VERCEL GUY
- generation_jobs: present/missing
- Storage / auth:
- Wallet / Stripe result:
- Homepage HTTP + CTAs:
- DDL or Vercel deploy needed?
- Questions for Render / Debugger:
```

---

## Do NOT

- Print Supabase service keys or Stripe secrets
- Rewrite gen/image handlers “while you’re here”
- Skip wallet check when credits/pay mentioned
- Spawn Render agent if D-box already did

---

## Related

- D-box skill: `percfect-d-box`
- Partners: `OPS_RENDER.md`, `OPS_DEBUGGER.md`
- Product homepage lane: `08_HOMEPAGE.md`
