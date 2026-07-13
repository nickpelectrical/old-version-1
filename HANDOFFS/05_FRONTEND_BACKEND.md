# FRONTEND CHROME — BACKEND HANDOFF SHEET

**Lane:** Template context, routes that serve pages (no generation logic changes)  
**Files:** `app.py` — `render_template` context only · `credit_wallet` display helpers

**Parent:** [05_FRONTEND.md](05_FRONTEND.md) · **Frontend:** [05_FRONTEND_FRONTEND.md](05_FRONTEND_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches chrome-related **backend** (context injectors, shared routes) appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.  
**Gen logic belongs in** `06_BACKEND_BACKEND.md` or product backend sheets.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Template context (typical)

```python
# base.html receives: user, picture_credits, stripe_pk, packages, is_admin, ...
# Per-page: studio_mode, pack_cost, theme body_class
```

### Safe chrome routes

```python
# Hub, legal, login/register shells — no xAI calls in route body
```

### Out of scope (do not edit from chrome lane)

```text
studio_task_handlers.py · generate_image_xai · xai_keys · CHARACTER_* prompts
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_05_FRONTEND_BACKEND](changes/HISTORY_05_FRONTEND_BACKEND.md) (359 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_05_CHROME_BE.md`
