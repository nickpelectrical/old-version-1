---
name: percfect-stack-triage
description: >
  Stack Triage: MUST spawn Wing B (Supabase+Vercel) at the same time as Wing A
  (Render logs + Code/GitHub + Stripe webhooks). Two agents parallel, then reconvene
  including Stripe→wallet. Use when Nick says stack triage, error checker, full stack,
  debug everything, both wings, or runs /percfect-stack-triage or /stack-triage.
---

# Percfect Stack Triage

**One slash to run the full ops squad.** You are the **orchestrator only** — not a fourth specialist who re-does everyone’s work.

**Slash:** `/percfect-stack-triage` · **`/stack-triage`**

**Prefer full three-agent box:** **`/d-box`** (`percfect-d-box`) — Render + Supabase/Vercel + Debugger handoffs. This skill is the older **two-wing** path; D-box is the default for “fix it fast.”

**Specialists (do not duplicate their full skill text — load them):**

| Wing | Skills | Hosts / money |
|------|--------|----------------|
| **A** (you + optional code) | `percfect-error-log-master` + `percfect-code-master` | **Render** logs, GitHub, app code, **Stripe checkout/webhook** |
| **B** (spawned agent) | `percfect-supabase-vercel-master` (`supabasemaster`) | **Supabase** + **Vercel** homepage, **wallet/credits after Stripe** |

### HARD RULE

```
stack-triage / error-log-master starts
        │
        ├──► SPAWN agent Wing B  (Supabase + Vercel)     ← FIRST
        └──► YOU Wing A          (Render + Stripe logs)  ← SAME TIME
        │
        └──► RECONVENE (including Stripe → credits seam)
```

**Two agents working at the same time is mandatory.**  
Do not only check Render. Do not “do Supabase after.” Spawn first.

**Keys:** `HANDOFFS/keys.txt` (gitignored). Never print secret values.  
**Board:** `.grok/skills/percfect-stack-triage/references/integration-board.md`

---

## Stripe — which wing? (both)

Stripe is **split across wings** — must appear on the board every triage:

| Piece | Wing | Where |
|-------|------|--------|
| Checkout session, webhook route, signature, price IDs | **A** | Render Flask `app.py`, `STRIPE_*` env, Render logs |
| Credits actually landed on user, `stripe_customer_id`, wallet columns | **B** | Supabase `users` / wallet via `credit_wallet.py` data |
| “Buy credits” link from marketing site | **B** | Vercel homepage CTA → real Studio route |
| Price table / pack math in code | **A** | `credit_wallet.py`, Code Master |

If Nick says pay/credits/buy broken: both wings **must** report on Stripe even if gen looks fine.

---

## When to use

- “Site is broken / slow / down” / **error checker**
- “Check all the logs”
- Credits / Stripe / buy not working
- Full stack / both wings

**Skip full squad** only for pure UI, pure GO speed with no incident, or pure support voice.

---

## STARTUP (do in this order, every time)

### 0. Restate the incident (1–2 lines)

Same text into Wing B spawn prompt.

### 1. SPAWN Wing B first (mandatory — before you dig Render)

```
spawn_subagent:
  subagent_type: general-purpose
  description: Wing B Supabase Vercel
  prompt: |
    You are WING B — Supabase/Vercel Master (supabasemaster).
    Load: .grok/skills/percfect-supabase-vercel-master/SKILL.md
    Orchestrator: stack-triage. Wing A is checking Render + Stripe webhooks + GitHub NOW.
    Nick's incident: <PASTE>
    Check in parallel:
    - Supabase: generation_jobs, storage, auth, user credits/wallet, stripe_customer_id
    - Vercel: percfectai.com + buy/CTA links
    - Stripe RESULT side: did payment update balances in DB?
    Wing B report only. No secrets. No deploy unless Nick already said yes.
```

### 2. Wing A in parallel (parent — do not wait for B to finish starting)

1. Load **error-log-master** triage + **code-master** as needed  
2. Render logs **including Stripe**:

```bash
cd /Users/nickperc/percfectstudios
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --summary
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --grep "stripe|webhook|checkout|timeout|Exception|failed|generation-job"
```

3. Smoke: `task-handlers` (optional)

### 3. Wait for Wing B → RECONVENE

Must include **Stripe → wallet** seam. Both wings required.

### 4. Single next action (1–3 bullets; deploy only Nick yes)

---

## Integration board (must output)

```markdown
## Stack Triage — Integration board

### Incident
- Symptom:
- Window:
- Live Render commit:
- Homepage HTTP:

### Wing A — Render + GitHub + Stripe routes
- Gen/jobs/errors:
- Stripe checkout/webhook:

### Wing B — Supabase + Vercel + wallet after pay
- DB/jobs/storage:
- Credits / stripe_customer_id:
- Homepage:

### Seams
| Seam | OK/BAD | Evidence | Fix owner |
|------|--------|----------|-----------|
| GitHub → Render | | | |
| Render → Supabase | | | |
| **Stripe → wallet (pay → credits)** | | | A routes + B DB |
| Browser → job poll | | | |
| Vercel homepage → Studio / buy | | | |
| Cross-area other | | | |

### Next action
1.
2. Deploy? (Nick yes required)
```

---

## Severity (set once for Nick)

| Level | Meaning |
|-------|---------|
| **P0** | Site/gen completely broken |
| **P1** | One product surface broken |
| **P2** | Slow / flaky / migration warn |
| **P3** | One-off / content filter / noise |

---

## Rules

1. **Orchestrate** — spawn B, run A, merge. Don’t re-implement Supabase deep dives in the parent if B already did.
2. **No secret dumps** — key lengths OK; values never.
3. **No thrash deploys** — diagnose first; one deploy after Nick yes.
4. **Lane respect** — patches still claim Backend/Frontend/etc. in `ACTIVE_AGENTS.md` when editing.
5. **Logbook** — short entry when triage causes a code change; optional for pure read-only triage.

---

## Related (specialists)

| Skill | Path |
|-------|------|
| Error Log Master | `.grok/skills/percfect-error-log-master/SKILL.md` |
| Code Master | `.grok/skills/percfect-code-master/SKILL.md` |
| Supabase/Vercel Master | `.grok/skills/percfect-supabase-vercel-master/SKILL.md` |
| GO scale | `.grok/skills/percfect-generation-optimization/SKILL.md` |
| Keys | `HANDOFFS/keys.txt` |
| Coordination | `HANDOFFS/00_COORDINATION.md` |
