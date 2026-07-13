# FRONTEND / BACKEND HANDOFF RULE (all lanes)

**Every product lane has two sheets:**

| Sheet | Name pattern | Contents |
|-------|----------------|----------|
| Frontend | `NN_LANE_FRONTEND.md` | UI templates, page JS, user flows |
| Backend | `NN_LANE_BACKEND.md` | Routes, handlers, prompts, keys, jobs |

## Structure (both sheets)

1. **Top — ORIGINAL CODE** (canonical snapshot; do not overwrite without Nick)
2. **Bottom — CHANGE LOG** (append only)

## Change logs (three layers)

1. **ORIGINAL CODE** — top of `NN_LANE_FRONTEND.md` / `NN_LANE_BACKEND.md` (Nick only)
2. **Full git history** — `changes/HISTORY_NN_LANE_*.md` (auto: `python3 scripts/build_handoff_history.py`)
3. **New agent = new page** — `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` when **you** touch that lane

See **[changes/README.md](changes/README.md)** and **[changes/sessions/INDEX.md](changes/sessions/INDEX.md)**.

Session page lines (bold + date + agent):

`**YYYY-MM-DD · [agent # or nickname] · what changed · commit`**

## Characters prompts (special)

**NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.**  
Only on `02_CHARACTERS_BACKEND.md` + `app.py` `CHARACTER_*` block.

## Lanes

| Lane | Frontend sheet | Backend sheet |
|------|----------------|---------------|
| Photos | `01_PHOTOS_FRONTEND.md` | `01_PHOTOS_BACKEND.md` |
| Characters | `02_CHARACTERS_FRONTEND.md` | `02_CHARACTERS_BACKEND.md` |
| Arena | `03_ARENA_FRONTEND.md` | `03_ARENA_BACKEND.md` |
| Motion | `04_MOTION_FRONTEND.md` | `04_MOTION_BACKEND.md` |
| Chrome | `05_FRONTEND_FRONTEND.md` | `05_FRONTEND_BACKEND.md` |
| Backend | `06_BACKEND_FRONTEND.md` | `06_BACKEND_BACKEND.md` |
| Support | `07_SUPPORT_FRONTEND.md` | `07_SUPPORT_BACKEND.md` |
| Homepage | `08_HOMEPAGE_FRONTEND.md` | `08_HOMEPAGE_BACKEND.md` |