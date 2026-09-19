# HOMEPAGE — FRONTEND HANDOFF SHEET

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**Lane:** Marketing site UI (Vercel)  
**Repo:** `~/percfectai-site` (not `percfectstudios`)  
**Live:** https://percfectai.com/

**Parent:** [08_HOMEPAGE.md](08_HOMEPAGE.md) · **Backend:** [08_HOMEPAGE_BACKEND.md](08_HOMEPAGE_BACKEND.md)

---

## ⛔ LAW

Anyone who touches Homepage **frontend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.  
Deploy: **`python3 deploy.py`** — git push alone does not ship marketing.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84` (Studio); homepage repo separate

### CTAs (must hit real Studio routes)

```text
/percfectstudios
/percfectstudios/photos
/studios/percfectcharacter
/login · /register
```

### Scope

```text
~/percfectai-site/** — marketing HTML/CSS/JS only
No Flask gen logic in this repo
```

### Integration

```text
Studio runs on Render (percfectstudios) — homepage links only
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_08_HOMEPAGE_FRONTEND](changes/HISTORY_08_HOMEPAGE_FRONTEND.md) (0 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_08_HOMEPAGE_FE.md`
