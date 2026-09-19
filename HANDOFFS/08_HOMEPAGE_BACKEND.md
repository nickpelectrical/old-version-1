# HOMEPAGE — BACKEND HANDOFF SHEET

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**Lane:** Vercel deploy, env, rewrites to Studio (no Flask in homepage repo)  
**Repo:** `~/percfectai-site`

**Parent:** [08_HOMEPAGE.md](08_HOMEPAGE.md) · **Frontend:** [08_HOMEPAGE_FRONTEND.md](08_HOMEPAGE_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches Homepage **backend/deploy** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13

### Deploy

```bash
cd ~/percfectai-site && python3 deploy.py
```

### Rewrites / proxy

```text
Vercel rewrites → Render Studio for /percfectstudios/* and /studios/*
Check vercel.json / project settings in percfectai-site repo
```

### Out of scope

```text
studio_task_handlers · xai_keys · CHARACTER_* — all in percfectstudios repo
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_None](changes/HISTORY_None.md) (0 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_08_HOMEPAGE_BE.md`
