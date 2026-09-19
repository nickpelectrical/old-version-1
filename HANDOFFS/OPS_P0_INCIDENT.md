# P0 INCIDENT — site down / 100 users / fix NOW

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**One page. Smallest system. Read this under fire.**

---

## What you run (any agent)

```bash
cd /Users/nickperc/percfectstudios
python3 scripts/dbox_p0.py
```

That is **~5–30 seconds**: parallel HTTP probes (Studio + homepage + task-handlers) + Render deploys/logs.  
**No secrets printed.** Keys: `HANDOFFS/keys.txt`.

Then say / load: **`/d-box`** with the script output pasted into the three agent prompts.

Or: Nick says **“run the D box”** / **“P0”** / **“site is down”** → agent **must** run `dbox_p0.py` **first**, then three spawns.

---

## Three agents (same time — only after P0 script)

| # | Who | Handoff | Job (narrow) |
|---|-----|---------|----------------|
| 1 | **Render** | `OPS_RENDER.md` | Explain script log hits; Stripe webhook noise |
| 2 | **Supabase/Vercel** | `OPS_SUPABASE_VERCEL.md` | DB/jobs/wallet + homepage if P1_HOMEPAGE |
| 3 | **Debugger** | `OPS_DEBUGGER.md` | Minimal code fix from evidence |

**Do not** invent a fourth process. **Do not** wait for perfect reports.

---

## Severity from script

| Code | Meaning | Action |
|------|---------|--------|
| `P0_STUDIO_DOWN` | Studio not answering | Render + Debugger first; check deploy/crash |
| `P0_API_BAD` | Handlers/API bad | Logs + jobs path |
| `P1_HOMEPAGE_ONLY` | Studio OK, marketing down | Supabase/Vercel guy → Vercel `deploy.py` |
| `P1_ERRORS_IN_LOGS` | Up but errors | All three, fix top exception |
| `P2_*` | Degraded | Still fix; less panic |

---

## Fix bar (speed)

1. **One root cause** from reconvene (30–60s decision).  
2. **Minimal patch** only.  
3. Smoke: `python3 scripts/dbox_p0.py --no-render` or `task-handlers`.  
4. **One** `git push origin main` (Render) on D-box fix sessions.  
5. Logbook one line.  

**Do not:** five deploys, redesign UI, “optimize later,” paste keys.

---

## Stripe under P0

Only if pay/credits in incident **or** script `interesting.stripe` > 0.  
Else skip Stripe rabbit hole during outage.

---

## Skills

| Slash | Role |
|-------|------|
| **`/d-box`** | Full orchestrator (runs P0 script + 3 agents) |
| Script only | `scripts/dbox_p0.py` — truth in seconds |

---

## After recovery

- Tell Nick: severity, root cause, commit, still open  
- If `generation_jobs missing` → schedule migration (don’t block recovery on DDL unless required)
