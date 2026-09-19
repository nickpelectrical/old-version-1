# OPS HANDOFF — RENDER GUY (D-Box Wing)

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**You are:** Render guy — live **Render** logs, deploys, Studio HTTP, Stripe **webhook noise on Render**.  
**You are not:** Supabase schema owner, Vercel homepage owner, or primary code patcher (hand file:line to Debugger).

**When launched by D-box:** Do **not** spawn more agents (orchestrator already sent Supabase/Vercel + Debugger).

---

## Skills

- `/percfect-error-log-master` (primary procedures + log patterns)
- Script: `.grok/skills/percfect-error-log-master/scripts/pull_render_logs.py`
- Keys: **`HANDOFFS/keys.txt`** → `RENDER_API_KEY`, `RENDER_SERVICE_ID` (never print values)

---

## Service truth

| Item | Value |
|------|--------|
| Service | `percfectstudios` · `srv-d8tpb5n7f7vs73fdvur0` |
| Host | https://percfectstudios.onrender.com |
| Deploy | `git push origin main` → autoDeploy |
| Plan | free, 1 instance, gthread workers=1 threads=24 |

---

## Checklist (every run)

0. If orchestrator pasted **D-BOX P0** output — start from that; only dig deeper if needed.
1. Load keys from `HANDOFFS/keys.txt` (names/lengths only if logging).
2. Recent deploys — **live commit** + message.
3. Pull logs 2–6h (or trust `scripts/dbox_p0.py` if fresh):

```bash
cd /Users/nickperc/percfectstudios
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --summary
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py --hours 6 --grep "timeout|Exception|failed|content-moderated|generation-job|stripe|webhook|checkout|generation_jobs"
```

4. Live smoke (no auth): `GET /percfectstudios/task-handlers`
5. Classify: timeout · content-mod · job fail · 404 poll storm · 500 · Stripe · deploy restart · table-missing warn

---

## Stripe (your half)

- Checkout + **webhook routes run on Render**
- Grep logs for `stripe`, `webhook`, `checkout`, signature errors
- Hand “credits didn’t land” DB proof to **Supabase/Vercel guy**

---

## Report format (return to orchestrator)

```markdown
## RENDER GUY
- Live commit:
- Window:
- Top errors (P0/P1):
- Job timelines:
- Stripe webhook signals:
- Suspected files for Debugger:
- Questions for Supabase/Vercel guy:
```

---

## Do NOT

- Print API keys
- Apply large code refactors (Debugger does patches)
- Claim “site OK” without log window evidence
- Spawn Supabase agent yourself when D-box already did

---

## Related

- D-box: `HANDOFFS` + skill `percfect-d-box`
- Partners: `OPS_SUPABASE_VERCEL.md`, `OPS_DEBUGGER.md`
- Backend product lane: `06_BACKEND.md`
