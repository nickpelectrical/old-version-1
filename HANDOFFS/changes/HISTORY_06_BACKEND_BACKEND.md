# CHANGE HISTORY — 06_BACKEND_BACKEND

**Auto-built from git** · 20 commits

Regenerate: `python3 scripts/build_handoff_history.py`

New agent work → `sessions/YYYY-MM-DD_AGENTNAME_LANE.md` (see README.md).

---

**2026-07-12 · nickpelectrical · Round-robin all xAI keys for photo gen — stop pinning every job to key #0. ·** `studio_jobs.py`, `xai_keys.py`

**2026-07-12 · nickpelectrical · Speed up all xAI gens: fail-fast image, multi-key, adaptive video poll (GO). ·** `xai_keys.py`

**2026-07-12 · nickpelectrical · Image pool is only XAI_API_KEYS; chat uses the four dedicated keys only. ·** `xai_keys.py`

**2026-07-12 · nickpelectrical · Hard-separate chat, voice, and image API keys — no mixing. ·** `xai_keys.py`

**2026-07-12 · nickpelectrical · Keep speech on dedicated keys; only image/video shuffle XAI_API_KEYS. ·** `xai_keys.py`

**2026-07-12 · nickpelectrical · Speed up photo generation: fast model first, fail-fast on errors. ·** `xai_keys.py`

**2026-07-12 · nickpelectrical · Image/video generate: prefer all-models keys and try model id fallbacks. ·** `xai_keys.py`

**2026-07-12 · nickpelectrical · Ship PERCFECT CHARACTERS board: Start building, Precision, pack 40. ·** `credit_wallet.py`

**2026-07-12 · nickpelectrical · Fix Stripe checkout to charge UI pack amounts; unstick princess from Stripe. ·** `credit_wallet.py`

**2026-07-11 · nickpelectrical · Ship Photos 3-ref + Video single start frame ·** `credit_wallet.py`

**2026-07-11 · nickpelectrical · Character multi-ref photos: 2 credits each, @Image N prompts, max 7 ·** `credit_wallet.py`

**2026-07-10 · nickpelectrical · Fix character gen wallet + Motion file picker ·** `studio_jobs.py`

**2026-07-10 · nickpelectrical · Scale studio to 15 parallel task operators (single config bump) ·** `studio_jobs.py`

**2026-07-10 · nickpelectrical · Central studio task handler registry for all generation types ·** `studio_enqueue.py`, `studio_jobs.py`

**2026-07-10 · nickpelectrical · Async all generation types through 5-slot queue ·** `studio_jobs.py`

**2026-07-10 · nickpelectrical · Fix stuck jobs: 5 inline workers on web (5-key mode) ·** `studio_jobs.py`

**2026-07-10 · nickpelectrical · Scale studio to 100 parallel slots via Postgres queue + worker fleet ·** `studio_jobs.py`, `xai_keys.py`

**2026-07-10 · nickpelectrical · Async generation jobs: 5 parallel slots + xAI key pool ·** `studio_jobs.py`, `xai_keys.py`

**2026-07-09 · nickpelectrical · Video costs 6 credits per second; images stay 1 credit ·** `credit_wallet.py`

**2026-07-08 · nickpelectrical · Unified credit wallet with session passes and monthly subscriptions ·** `credit_wallet.py`
