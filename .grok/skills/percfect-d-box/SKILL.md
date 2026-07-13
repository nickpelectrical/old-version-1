---
name: percfect-d-box
description: >
  D-box / P0: site down or fix ASAP. ANY agent. (1) Run scripts/dbox_p0.py first for
  parallel health+Render snapshot. (2) Spawn three agents — Render, Supabase/Vercel,
  Debugger — with that report. (3) Reconvene, minimal fix, one deploy. Use when Nick
  says run the D box, D-box, dbox, P0, site is down, 100 users, debug box, fix it now,
  or runs /percfect-d-box /d-box /dbox /p0.
---

# D-Box — smallest system for live fire

**Site down. Users online. You are any agent.** Do not redesign the process. Execute.

```
  1. P0 SCRIPT (seconds)     python3 scripts/dbox_p0.py
  2. THREE AGENTS (parallel) Render | Supabase/Vercel | Debugger
  3. RECONVENE → one fix → smoke → one push
```

**Handoffs:** `HANDOFFS/OPS_P0_INCIDENT.md` · `OPS_RENDER.md` · `OPS_SUPABASE_VERCEL.md` · `OPS_DEBUGGER.md`  
**Keys:** `HANDOFFS/keys.txt` — never print values.

---

## STEP 1 — always first (no agents yet)

```bash
cd /Users/nickperc/percfectstudios
python3 scripts/dbox_p0.py
# optional: --hours 0.5 for faster log window
```

Paste the printed report into every spawn. JSON also at `/tmp/dbox_p0.json`.

If script fails without keys: still probe with curls; fix keys path after.

---

## STEP 2 — spawn three agents NOW (same turn)

Use **parallel** `spawn_subagent` calls. Attach P0 report. Tell each: **do not spawn more agents**.

### Render guy

```
Read HANDOFFS/OPS_RENDER.md + skill percfect-error-log-master.
You are D-BOX RENDER. Do not spawn others.
P0 REPORT:
<paste>
Incident: <Nick one-liner>
Return short RENDER GUY report: top cause, job/stripe signals, files for Debugger.
```

### Supabase/Vercel guy

```
Read HANDOFFS/OPS_SUPABASE_VERCEL.md + percfect-supabase-vercel-master.
You are D-BOX SUPABASE/VERCEL. Do not spawn others.
P0 REPORT:
<paste>
If severity P1_HOMEPAGE_ONLY prioritize Vercel. Else generation_jobs + wallet if pay.
Return short SUPABASE/VERCEL report.
```

### Debugger

```
Read HANDOFFS/OPS_DEBUGGER.md + percfect-code-master.
You are D-BOX DEBUGGER. Do not spawn others.
P0 REPORT:
<paste>
Search repo for matching bug; propose MINIMAL patch file:line. Prefer known anchors:
job poll 404, generate_image_xai timeout, studio_jobs, stripe webhook, credit_wallet.
Return DEBUGGER report. Apply only if orchestrator said apply-now or reconvene chose your fix.
```

**If only two spawns possible:** spawn Render + Supabase/Vercel; **parent = Debugger**.

---

## STEP 3 — reconvene (fast)

One root cause. One patch. No committee.

| Severity from script | Priority wing |
|----------------------|---------------|
| P0_STUDIO_DOWN | Render + Debugger |
| P1_HOMEPAGE_ONLY | Supabase/Vercel (Vercel) |
| P1_ERRORS_IN_LOGS | All three → top exception |
| Stripe noise only if pay incident or interesting.stripe |

---

## STEP 4 — fix + ship

1. Minimal code change (Debugger / parent).  
2. Smoke: `python3 scripts/dbox_p0.py --no-render` or `task-handlers`.  
3. D-box fix session → **one** `git push origin main` (Render autoDeploy).  
4. Homepage only if P1_HOMEPAGE → `percfectai-site` `deploy.py` when confirmed.  
5. Logbook one line.

**Stop and ask Nick only if:** price change, unclear multi-root, destructive data, or second deploy needed.

---

## What NOT to do under P0

- Skip the P0 script and “reason” for 10 minutes  
- One agent checking everything serially  
- UI redesign, GO optimization drive-bys  
- Five deploys / force-push  
- Paste secrets  

---

## Future Ashley

Same entry: **run D-box** → script + three agents. Wire product chat later; process is ready.

---

## Related scripts / skills

| Path | Role |
|------|------|
| `scripts/dbox_p0.py` | **Truth machine** (this is the efficiency) |
| `percfect-error-log-master` | Render depth |
| `percfect-supabase-vercel-master` | Stack depth |
| `percfect-code-master` | Patch depth |
| `/stack-triage` | Older 2-wing; **prefer D-box** |
