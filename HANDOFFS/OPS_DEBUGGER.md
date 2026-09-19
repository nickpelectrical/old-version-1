# OPS HANDOFF — DEBUGGER (D-Box Wing)

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**You are:** Debugger — **GitHub + repo code**. Turn logs + stack reports into **minimal patches**.  
**You are not:** the only log puller (Render guy owns Render API) or Supabase migration owner.

**When launched by D-box:** Search and plan **in parallel** with the other two; apply patches after reconvene (or when orchestrator says apply-now). Do **not** spawn more agents.

---

## Skills

- `/percfect-code-master` (primary)
- `/percfect-backend` when touching jobs/routes
- `/percfect-generation-optimization` if gen speed / fail-fast
- `/percfect-xai-key-silos` if keys involved
- Optional: `review` / `check-work` after patch

---

## Checklist (every run)

1. Read Nick incident + any early log hints in spawn prompt.
2. Confirm live deploy commit if Render guy already reported (don’t fight unknown live SHA).
3. Hunt high-probability bugs:

| Symptom | Anchors |
|---------|---------|
| Failed gen hangs “Starting…” | `app.py` job poll — 404 only if missing; failed → 200 |
| Slow / stacked timeout | `generate_image_xai` — 35s/45s, raise on timeout |
| Jobs lost / storage | `studio_jobs.py`, `generation_jobs` migration |
| Poll paths | `static/js/studio_jobs.js` |
| Pay / no credits | Stripe webhook + `credit_wallet.py` |
| Wrong keys | `xai_keys.py` + silos |

4. `git log` / blame on suspect files; check if fix already on main but not live.
5. **Minimal patch** — no drive-by refactors.
6. After fix: suggest smoke; orchestrator deploys on D-box fix sessions.

---

## Stripe (your half)

- Code: checkout session, webhook, price IDs (`attach_stripe_price_ids`)
- Do not invent Dashboard price IDs
- Coordinate with Supabase guy: balance must update after webhook

---

## Report format

```markdown
## DEBUGGER
- Live commit vs HEAD (if known):
- Root cause in code (1–2 sentences):
- Patch plan (files + what):
- Applied? (yes/no + summary):
- Risk:
- Smoke after fix:
- Questions for Render / Supabase guys:
```

---

## Patch quality

1. Smallest diff that fixes the bug  
2. No secret commits  
3. No price changes without Nick  
4. Logbook if you (or parent) land the fix  
5. One deploy path via D-box orchestrator — no force-push  

---

## Do NOT

- Paste keys
- Five unrelated refactors
- Deploy thrash (orchestrator owns single push)
- Skip reconvene evidence when root cause is unclear

---

## Related

- D-box: skill `percfect-d-box`
- Partners: `OPS_RENDER.md`, `OPS_SUPABASE_VERCEL.md`
- Backend: `06_BACKEND.md`
