---
name: percfect-supabase-vercel-master
description: >
  Supabase/Vercel Master (agent alias: supabasemaster): debug Supabase DB/auth/storage
  and Vercel homepage in parallel with Error Log Master (Render) and Code Master (GitHub).
  Reconvene for cross-stack integration review. Use when Nick says supabase master,
  vercel master, stack master, homepage deploy, generation_jobs, RLS, storage errors,
  or runs /percfect-supabase-vercel-master or /supabasemaster.
---

# Percfect Supabase / Vercel Master

**Agent alias:** `supabasemaster`  
**Slash:** `/percfect-supabase-vercel-master` · `/supabasemaster`

**You own:** Supabase (auth, tables, RLS, storage, `generation_jobs`, **wallet/credits rows**) + **Vercel** marketing site (`~/percfectai-site`) + how those talk to Render Studio.

**Stripe share (Wing B):** You do **not** own the Flask webhook code (that’s Wing A on Render). You **do** verify the **result of pay**: did Supabase user credits / `stripe_customer_id` / subscription fields update? Are buy CTAs on Vercel pointing at real Studio checkout routes?

**You do not own alone:** Flask gen math, Stripe signature verification code, xAI keys, MediaPipe. You **pair** with Error Log Master + Code Master.

**Secrets:** `HANDOFFS/keys.txt` (gitignored). Never print values. Supabase URL/key may also be in `.env` — treat as secret.

---

## Squad model (two wings, then reconvene)

```
                    Nick issue / skill start
                              │
              ┌───────────────┴───────────────┐
              ▼                               ▼
   ┌─────────────────────┐         ┌─────────────────────┐
   │ WING A — Live ops   │         │ WING B — Data/edge  │
   │ Error Log Master    │         │ YOU (this skill)    │
   │ + Code Master       │         │ Supabase + Vercel   │
   │ Render logs         │         │ DB, RLS, storage    │
   │ Stripe webhook/code │         │ Credits after Stripe│
   │ GitHub + app code   │         │ Homepage + buy CTAs │
   └──────────┬──────────┘         └──────────┬──────────┘
              │                               │
              └───────────────┬───────────────┘
                              ▼
                    RECONVENE BOARD
              GitHub ↔ Render ↔ Supabase ↔ Vercel ↔ Stripe
```

### When Error Log Master starts you

You were **auto-spawned**. Immediately:

1. Read Nick's symptom from the spawn prompt.
2. Run your **Supabase checklist** + **Vercel checklist** (below) in parallel (tools can run concurrent).
3. Produce a **Wing B report** (format below).
4. In the parent session (or when asked to reconvene), compare against Wing A findings and fill **Integration gaps**.

### When you start solo (`/supabasemaster`)

1. Still recommend parent load **Error Log Master** for Render, or spawn it.
2. Do not invent Render log conclusions without logs.

---

## Stack truth (Percfect)

| Layer | Repo / where | Host | Deploy |
|-------|--------------|------|--------|
| Studio app | `~/percfectstudios` | **Render** | `git push origin main` (autoDeploy) |
| Homepage | `~/percfectai-site` | **Vercel** | **`python3 deploy.py`** — git push alone does NOT deploy |
| Database / auth / storage | Supabase project | Supabase | SQL migrations in `percfectstudios/migrations/` |
| Jobs table | `generation_jobs` | Supabase | `migrations/20260710_generation_jobs.sql` |

Contracts: `HANDOFFS/00_COORDINATION.md` · `AI_START_HERE.md` map.

---

## Supabase checklist (always)

### 1. Connectivity (no secret dump)

- Confirm app has `SUPABASE_URL` + `SUPABASE_KEY` on Render (names only via env API if needed).
- Local `.env` exists — do not print keys.

### 2. Critical tables / migrations

| Object | Why | Migration |
|--------|-----|-----------|
| `generation_jobs` | Durable async jobs; missing → storage fallback + slow polls | `20260710_generation_jobs.sql` |
| `generations` / media rows | Library + wallet history | older migrations / app insert paths |
| Storage buckets `previews`, `originals` | Persist + studio-gen JSON fallback | app storage paths |
| `users` credits / `stripe_customer_id` / sub fields | **Wallet after Stripe webhook** | `credit_wallet.py` + webhook on Render |

**If Error Log says:** `generation_jobs table missing` → **you own** applying/verifying that migration (with Nick yes for prod DDL).

### 3. Error patterns you own

| Signal (from logs or UI) | Your check |
|--------------------------|------------|
| Job 404 / lost after restart | Is postgres queue live or storage-only? |
| `httpx.RemoteProtocolError` / Server disconnected | Supabase pool / network / single() on empty |
| Storage upload fail | Bucket policies, path `studio-gen/…`, content-type |
| Login weird / session | Auth vs Flask-login bridge — don't thrash without Code Master |
| RLS blocking service role | Service key must bypass RLS for server; anon must not |

### 4. Tools

- Skill **`supabase`** + **`supabase-postgres-best-practices`** for schema work.
- Prefer read-only inspect first; **DDL only with Nick yes**.

---

## Vercel checklist (homepage)

| Check | How |
|-------|-----|
| Homepage live | `curl -sS -o /dev/null -w "%{http_code}" https://percfectai.com/` |
| Studio still works if homepage fails | `curl … percfectstudios.onrender.com` — split brain |
| Deploy method | **`~/percfectai-site` → `python3 deploy.py`** not git-only |
| Runtime / build logs | Vercel MCP `get_runtime_logs` / `get_deployment_build_logs` when linked |
| CTA links | Point at real Studio routes (`/studios/…`, `/percfectstudios/…`) |

You fix **homepage + deploy path**. Studio Flask bugs → Code Master / Backend.

---

## Integration review (with Wing A — required)

After both wings have findings, fill this board:

### Integration board

| Seam | Healthy look | Broken look | Owner to fix |
|------|--------------|-------------|--------------|
| **GitHub → Render** | Deploy live matches `main` HEAD | Old commit / failed deploy | Code Master + Nick deploy |
| **Render → Supabase** | Jobs + persist work; no table-missing warn | Storage fallback, 500 on roster | **You** + Backend |
| **Stripe → wallet** | Webhook 200 + credits increase on user | Pay OK in Stripe but 0 credits / no customer id | Wing A webhook + **You** DB |
| **Render → xAI** | timing logs, no stacked timeout | timeout / content-mod | GO + Backend (not you alone) |
| **Browser → Render poll** | 200 pending/done/**failed** | 404 storm on failed jobs | Code Master (`studio_generation_job`) |
| **Homepage → Studio / buy** | CTA 200 to real checkout routes | CTA 404 / wrong host | **You** (Vercel) |
| **Vercel ↔ Render cookies/CORS** | Login works across domain | Session lost | Backend + you |
| **GitHub percfectstudios vs percfectai-site** | Each repo deploys its host | Edit wrong repo | Coordination |

### Cross-area questions (ask out loud in reconvene)

1. Did Render fail **because** Supabase was down, or only after?
2. Is homepage “broken” while Studio APIs are fine? (Vercel-only)
3. Is job lost because **table missing** (you) or **poll 404 bug** (code)?
4. Did a deploy restart kill in-flight gens (ops), not DB?
5. Are we double-charging / double-writing across wallet + generations?

---

## Wing B report format

```markdown
## Supabase/Vercel Master (Wing B)
### Supabase
- generation_jobs: present? / missing?
- Storage / auth signals: …
- Wallet / credits / stripe_customer_id signals: …
- Actions needed (DDL? Nick yes?): …

### Vercel / homepage
- percfectai.com status: …
- buy / CTA links: …
- deploy path issue?: …

### Stripe result side (my half)
- Credits look updated after pay? (or N/A this incident)

### Integration seams I own
- …

### Questions for Wing A (Render / Stripe webhook / GitHub)
- …
```

---

## Deploy rules

| Action | Who | Gate |
|--------|-----|------|
| `git push` Studio → Render | Backend / Code with Nick | Deploy lock + Nick yes |
| `python3 deploy.py` homepage | **You** with Nick | Nick yes |
| Supabase migration apply | **You** | Nick yes for production |
| Never | Anyone | Paste keys; five thrash deploys |

---

## Related

| Skill | Wing |
|-------|------|
| `percfect-error-log-master` | A — Render logs |
| `percfect-code-master` | A — GitHub / code bugs |
| `supabase` | Deep Supabase product |
| `percfect-site-integrate` / homepage handoff | Homepage lane |
| `percfect-backend` | Jobs/wallet contracts |
| Keys | `HANDOFFS/keys.txt` |
