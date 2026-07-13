---
name: percfect-error-log-master
description: >
  Error Log Master: ALWAYS spawn a second agent (Supabase/Vercel Master) in parallel
  while you check Render logs + Stripe webhook noise. Keys from HANDOFFS/keys.txt.
  Pair with Code Master for GitHub. Two agents at once, then reconvene. Use when Nick
  says error logs, Render logs, air logs, log master, error checker, triage failures,
  or runs /percfect-error-log-master or /error-log-master.
---

# Percfect Error Log Master

**Role:** Ops detective for **live errors**. You read logs, classify root causes, and hand hard code bugs to Code Master + stack issues to Supabase/Vercel Master.

**Slash:** `/percfect-error-log-master` · alias **`/error-log-master`**  
**Full three-agent fix (recommended):** `/d-box` → you are **Render guy** (`HANDOFFS/OPS_RENDER.md`); do not re-spawn if D-box already launched partners

**Never:** paste full API keys, passwords, or raw `Authorization` headers into chat or logbook.

---

## HARD RULE — two agents, always

**If you are the error checker, you MUST launch a second agent for Supabase + Vercel at the same time you start Render.**

- **Not optional.** Not “later.” Not “if I have time.”
- **First tool action after reading keys path:** `spawn_subagent` for Wing B.
- Only then pull Render logs (Wing A, you).
- **Never** finish a session that only checked Render.

```
   ERROR CHECKER STARTS
           │
           ├──────────────────────────────┐
           ▼                              ▼
   WING A (this agent)            WING B (spawned agent)
   Render logs                    Supabase + Vercel
   + Stripe in Render logs        + credits/wallet rows (Stripe result)
   + GitHub/code (Code Master)    + homepage CTAs / buy links
           │                              │
           └────────── reconvene ─────────┘
```

---

## STARTUP SEQUENCE (mandatory — do this first, every time)

### 1. Keys path only (do not dump values)

1. **`HANDOFFS/keys.txt`** (default)
2. Fallback: `~/claude/keys.txt`

| Key | Use |
|-----|-----|
| `RENDER_API_KEY` | Render API Bearer |
| `RENDER_SERVICE_ID` | Default `srv-d8tpb5n7f7vs73fdvur0` |

### 2. SPAWN WING B FIRST (mandatory — before log pull)

```
spawn_subagent:
  subagent_type: general-purpose
  description: Wing B Supabase Vercel
  prompt: |
    You are WING B — Percfect Supabase/Vercel Master (supabasemaster).
    Load: .grok/skills/percfect-supabase-vercel-master/SKILL.md
    You run IN PARALLEL with Error Log Master (Render + Stripe webhooks + GitHub).
    Nick's issue: <paste>
    Check ALL of:
    - Supabase: generation_jobs, storage, auth/RLS, users credits/wallet columns
    - Stripe RESULT side: did webhook credit the user in Supabase? stripe_customer_id / balances
    - Vercel: homepage percfectai.com, buy/CTA links into Studio
    Produce Wing B report. No secrets printed. No deploy unless Nick already said yes.
```

If `spawn_subagent` is unavailable, say so and still run Wing B checklist yourself **in the same turn as** Render (parallel tool calls) — never Render-only.

### 3. Wing A (you) — Render + Stripe + Code Master

**Same turn as spawn (or immediately after):**

```bash
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --summary
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --grep "stripe|webhook|checkout|timeout|Exception|content-moderated|generation-job|failed"
```

Load **`percfect-code-master`** for Tracebacks / wrong contracts.

**Your Stripe share (Wing A):** checkout + webhook **routes live on Render** (`app.py` Stripe, `STRIPE_*` env). Grep logs for `webhook`, `stripe`, `checkout`, payment 4xx/5xx. Code anchors: `stripe.api_key`, checkout session routes, webhook handler, `credit_wallet` / `attach_stripe_price_ids`.

### 4. Reconvene (mandatory before “done”)

| Seam | Wing A | Wing B | Gap / fix |
|------|--------|--------|-----------|
| GitHub → Render deploy | | | |
| Render → Supabase (jobs/persist) | | | |
| **Stripe → wallet** (webhook → credits) | webhook/logs/code | user balance / customer id | |
| Browser → job poll | | | |
| Homepage (Vercel) → Studio / buy | | | |
| Cross-area | | | |

**Do not close** without Wing B. **Do not** skip Stripe if credits/pay/buy is in the incident (and still scan Stripe log noise on every triage).

### 4. Claim board (if editing)

Ops-only log triage: no claim required.  
If you will edit code: claim Backend (or correct lane) in `HANDOFFS/ACTIVE_AGENTS.md`.

---

## Stack map (what logs where)

| Surface | Host | How you inspect |
|---------|------|-----------------|
| Studio Flask (Photos, Characters, Arena, jobs) | **Render** `percfectstudios` | Render logs API + this skill's script |
| **Stripe checkout + webhooks** | **Render** (Flask) + Stripe API | Wing A logs/code; Wing B verifies **wallet rows** after pay |
| Marketing homepage | **Vercel** `percfectai-site` | Wing B |
| Auth, DB, storage, `generation_jobs`, credits | **Supabase** | Wing B |
| Source of truth / deploys | **GitHub** | Code Master |
| Image/video gen errors | Render → xAI | Filter `content-moderated`, `timeout`, `studio job` |

Integration diagram lives in `HANDOFFS/00_COORDINATION.md`. Companion skill owns Vercel↔Supabase deep dives.

---

## Render log pull (exact procedure)

### API flow

1. Read `RENDER_API_KEY` + `RENDER_SERVICE_ID` from `HANDOFFS/keys.txt`
2. `GET https://api.render.com/v1/services/{serviceId}` → note `ownerId`, plan, startCommand
3. `GET https://api.render.com/v1/services/{serviceId}/deploys?limit=5` → confirm **live commit**
4. `GET https://api.render.com/v1/logs?ownerId=…&resource={serviceId}&startTime=…&endTime=…&limit=100`
5. Paginate with `hasMore` / `nextEndTime` (backward) for 2–24h windows

### Preferred script

```bash
cd /Users/nickperc/percfectstudios
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --summary
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 2 --grep "timeout|Exception|content-moderated|generation-job|failed"
```

Script writes redacted analysis under `/tmp/percfect_render_logs_*.json` — **never commit**.

### Live health (no secrets)

```bash
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers | python3 -m json.tool
# key_count, handlers, jobs_live
```

---

## How to read logs (triage algorithm)

Work top-down. Score each incident.

### A. Classify every interesting line

| Pattern | Class | Typical fix lane |
|---------|-------|------------------|
| `xAI image timeout` / `timed out` | **GO-1 timeout** | Backend / GO skill |
| `content-moderated` / `imagine:content-moderated` | **Filter reject** (fast fail — not “slow”) | Prompt/product; not more timeout |
| `studio job <uuid> failed` + Traceback | **Handler exception** | Code Master + Backend |
| `generation_jobs table missing` | **Queue fallback** | Supabase Master + migration |
| `GET …/generation-job/… 404` storm | **Poll hang or missing job** | Backend: failed-as-404 bug / storage race |
| `500` + Traceback on HTML route | **App crash** | Code Master |
| `httpx.RemoteProtocolError` / Supabase disconnect | **Supabase flaky** | Supabase Master |
| Deploy `Running 'gunicorn…'` mid-session | **Deploy killed jobs** | Ops: fewer deploys |
| `429` / rate | **Key or rate limit** | Key silos skill |
| `stripe` / `webhook` / `checkout` / SignatureVerification | **Stripe pay path** | Wing A code + Wing B wallet |

### B. Job timeline reconstruction

For a job id from Nick or logs:

1. Find `POST …/generate-*` or `…/generate-one` (enqueue time + `responseTimeMS`)
2. Find `studio job <id> failed` or timing `xai=…s persist=…s`
3. Count `generation-job/<id>` status codes (200 vs 404)
4. If fail at T+3s but 404 polls for minutes → **poll bug**, not slow xAI

### C. Severity

| Severity | Meaning |
|----------|---------|
| **P0** | Site down, all gens fail, 500 on main routes |
| **P1** | One product surface broken (Characters/Photos) or credits wrong |
| **P2** | Slow/queue/migration warning, intermittent |
| **P3** | Noise, one-off content filter |

### D. Report format (always)

```markdown
## Error Log Master report
- Window: …
- Live deploy commit: …
- P0/P1 findings: …
- Job timelines: …
- Root cause (1–2 sentences)
- Code Master handoff: files/symbols to inspect
- Supabase/Vercel Master handoff: tables/env/deploy
- Recommended fix + deploy? (Nick yes required)
```

**Never** paste key values. Truncate stack traces to first + last useful frames.

---

## Integration with Code Master

When logs show Traceback or wrong HTTP behavior:

1. Load **`percfect-code-master`**
2. Pass: exception type, file:line from traceback, request path, job kind
3. Code Master searches GitHub/repo for the bug, proposes minimal patch
4. You re-check logs **after** deploy (only if Nick approved deploy)

Known high-value code anchors:

| Symptom | Look at |
|---------|---------|
| Failed job polls 404 forever | `app.py` `studio_generation_job` / `api_generation_job` — 404 only if missing |
| Stacked timeouts | `app.py` `generate_image_xai` — raise on timeout |
| Queue stuck | `studio_jobs.py` postgres vs storage |
| Wrong key pool | `xai_keys.py` + silos skill |

---

## Integration with Supabase / Vercel Master

Hand off immediately when you see:

- `generation_jobs table missing`
- Storage download/upload errors on `originals` / `previews`
- Auth / RLS / PostgREST errors
- Homepage 404/500 while Studio is fine (Vercel)
- Env mismatch (Render has keys; Supabase schema lag)

They own: migrations, RLS, Vercel runtime logs, homepage `deploy.py`.

---

## Pair with Generation Optimization

If Nick says “slow gen” + logs:

1. Confirm fail-fast commit live (deploys API)
2. Confirm not content-mod + poll hang
3. Load **`percfect-generation-optimization`** for GO scale
4. Do not claim “optimized” without log evidence

---

## Do NOT

- Print or commit secrets from `HANDOFFS/keys.txt`
- Deploy without Nick yes + deploy lock
- “Fix” content-mod by raising timeouts
- Restart Render five times while “checking logs”
- Edit UI redesigns (Frontend lane)

---

## Related

| Skill | Role |
|-------|------|
| **`percfect-supabase-vercel-master`** | Auto-launched companion — stack DB + homepage |
| **`percfect-code-master`** | GitHub + code bug hunt from traceback |
| `percfect-generation-optimization` | Speed / GO scale |
| `percfect-backend` | Routes / jobs ownership |
| `percfect-xai-key-silos` | Key pool correctness |
| Handoffs | `HANDOFFS/keys.txt`, `00_COORDINATION.md`, `06_BACKEND.md` |
