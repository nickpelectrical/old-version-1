# CODE MAP — absolute paths (every agent, no guessing)

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**Repo root:** `/Users/nickperc/percfectstudios`  
**Live Studio:** https://percfectstudios.onrender.com  

If Nick says “show me the code” / “character page” → open these files.  
**Do not** invent paths. **Do not** only quote handoff prose.

---

## PERCFECT CHARACTERS ← primary product code

| What | Absolute path |
|------|----------------|
| **LIVE URL** | https://percfectstudios.onrender.com/studios/percfectcharacter |
| **Main page (UI + board + page JS)** | `/Users/nickperc/percfectstudios/templates/percfect_character.html` |
| **Profile modal HTML** | `/Users/nickperc/percfectstudios/templates/partials/char_profile_modal.html` |
| **Profile / roster JS** | `/Users/nickperc/percfectstudios/static/js/character_profile.js` |
| **Shop template** | `/Users/nickperc/percfectstudios/templates/character_shop.html` |
| **Trading cards proto** | `/Users/nickperc/percfectstudios/templates/proto_trading_cards.html` |
| **Mock (not product)** | `/Users/nickperc/percfectstudios/templates/characters_live.html` |
| **Routes + Precision search** | `/Users/nickperc/percfectstudios/app.py` (search `@app.route("/studios/percfectcharacter`) |
| **Job handlers** | `/Users/nickperc/percfectstudios/studio_task_handlers.py` (`character_one`, `character_precision_seed`, finalize, refine, restyle, split…) |
| **Job poll / async** | `/Users/nickperc/percfectstudios/static/js/studio_jobs.js` · `studio_jobs.py` · `studio_enqueue.py` |
| **Credits** | `/Users/nickperc/percfectstudios/credit_wallet.py` |
| **Image keys** | `/Users/nickperc/percfectstudios/xai_keys.py` |
| **Lane handoff** | `HANDOFFS/02_CHARACTERS.md` · [FE](02_CHARACTERS_FRONTEND.md) · [BE](02_CHARACTERS_BACKEND.md) |
| **Change archive** | `HANDOFFS/changes/HISTORY_02_CHARACTERS_*.md` · `changes/sessions/` |
| **Skill** | `/Users/nickperc/percfectstudios/.grok/skills/percfect-characters/SKILL.md` |

```bash
# open for recording
open /Users/nickperc/percfectstudios/templates/percfect_character.html
open /Users/nickperc/percfectstudios/HANDOFFS/02_CHARACTERS.md
```

---

## PHOTOS

| What | Absolute path |
|------|----------------|
| LIVE | https://percfectstudios.onrender.com/percfectstudios/photos |
| Template | `/Users/nickperc/percfectstudios/templates/percfectstudios.html` |
| Jobs JS | `/Users/nickperc/percfectstudios/static/js/studio_jobs.js` |
| Handlers | `studio_task_handlers.py` → `handle_image`, `handle_batch` |
| Handoff | `/Users/nickperc/percfectstudios/HANDOFFS/01_PHOTOS.md` |

---

## ARENA

| What | Absolute path |
|------|----------------|
| LIVE | …/studios/percfectcharacter/arena |
| Template | `/Users/nickperc/percfectstudios/templates/proto_arena_stage.html` (and related) |
| Handoff | `/Users/nickperc/percfectstudios/HANDOFFS/03_ARENA.md` |

---

## MOTION / FRONTEND / BACKEND / SUPPORT / HOMEPAGE

| Lane | Handoff | Main code |
|------|---------|-----------|
| Motion | `HANDOFFS/04_MOTION.md` | `templates/percfectmotion.html`, `motion_analyzer/` |
| Frontend | `HANDOFFS/05_FRONTEND.md` | `templates/base.html`, shared CSS/JS |
| Backend | `HANDOFFS/06_BACKEND.md` | `app.py`, `studio_*`, `credit_wallet.py`, `xai_keys.py` |
| Support | `HANDOFFS/07_SUPPORT_AGENCY.md` | Vanessa/support routes + `static/js/vanessa_*.js` |
| Homepage | `HANDOFFS/08_HOMEPAGE.md` | `~/percfectai-site` (not this repo) |

---

## OPS / D-BOX

| What | Path |
|------|------|
| P0 script | `/Users/nickperc/percfectstudios/scripts/dbox_p0.py` |
| Keys | `/Users/nickperc/percfectstudios/HANDOFFS/keys.txt` (gitignored) |
| OPS handoffs | `OPS_P0_INCIDENT.md`, `OPS_RENDER.md`, `OPS_SUPABASE_VERCEL.md`, `OPS_DEBUGGER.md` |
