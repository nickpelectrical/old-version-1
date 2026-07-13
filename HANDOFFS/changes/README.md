# CHANGE LOG SYSTEM — all lanes

## Three layers

| Layer | Where | Who writes |
|-------|--------|------------|
| **Original code** | Top of `NN_LANE_FRONTEND.md` / `NN_LANE_BACKEND.md` | Nick only |
| **Full git history** | `changes/HISTORY_NN_LANE_*.md` | Auto (run `scripts/build_handoff_history.py`) |
| **Agent session page** | `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` | **Each new agent** when they touch that lane |

## New agent = new page

When **you** change code on a lane, create **one new file** (do not append to another agent’s page):

```
HANDOFFS/changes/sessions/2026-07-13_Agent-7_02_CHARACTERS_BACKEND.md
```

**Filename:** `YYYY-MM-DD_[agent-nickname]_LANE.md`  
**LANE codes:** `01_PHOTOS_FE` · `01_PHOTOS_BE` · `02_CHARACTERS_FE` · `02_CHARACTERS_BE` · `03_ARENA_FE` · `03_ARENA_BE` · `04_MOTION_FE` · `04_MOTION_BE` · `05_CHROME_FE` · `05_CHROME_BE` · `06_BACKEND_FE` · `06_BACKEND_BE` · `07_SUPPORT_FE` · `07_SUPPORT_BE` · `08_HOMEPAGE_FE` · `08_HOMEPAGE_BE`

## Session page template

```markdown
# SESSION — [agent nickname] — [lane] — [date]

**Agent:** Agent-7 (Nick assigned)
**Lane:** 02_CHARACTERS_BACKEND
**Commits:** a537464, a78c336

---

**2026-07-13 · Restored Jul 10 prompts + facing forward · `a537464`**

**2026-07-13 · Prompt guard comment · `a78c336`**
```

## History index

| Lane | Frontend history | Backend history |
|------|------------------|-----------------|
| Photos | [HISTORY_01_PHOTOS_FRONTEND.md](HISTORY_01_PHOTOS_FRONTEND.md) | [HISTORY_01_PHOTOS_BACKEND.md](HISTORY_01_PHOTOS_BACKEND.md) |
| Characters | [HISTORY_02_CHARACTERS_FRONTEND.md](HISTORY_02_CHARACTERS_FRONTEND.md) | [HISTORY_02_CHARACTERS_BACKEND.md](HISTORY_02_CHARACTERS_BACKEND.md) |
| Arena | [HISTORY_03_ARENA_FRONTEND.md](HISTORY_03_ARENA_FRONTEND.md) | [HISTORY_03_ARENA_BACKEND.md](HISTORY_03_ARENA_BACKEND.md) |
| Motion | [HISTORY_04_MOTION_FRONTEND.md](HISTORY_04_MOTION_FRONTEND.md) | [HISTORY_04_MOTION_BACKEND.md](HISTORY_04_MOTION_BACKEND.md) |
| Chrome | [HISTORY_05_FRONTEND_FRONTEND.md](HISTORY_05_FRONTEND_FRONTEND.md) | [HISTORY_05_FRONTEND_BACKEND.md](HISTORY_05_FRONTEND_BACKEND.md) |
| Backend | [HISTORY_06_BACKEND_FRONTEND.md](HISTORY_06_BACKEND_FRONTEND.md) | [HISTORY_06_BACKEND_BACKEND.md](HISTORY_06_BACKEND_BACKEND.md) |
| Support | [HISTORY_07_SUPPORT_FRONTEND.md](HISTORY_07_SUPPORT_FRONTEND.md) | [HISTORY_07_SUPPORT_BACKEND.md](HISTORY_07_SUPPORT_BACKEND.md) |

## Regenerate all git histories

```bash
python3 scripts/build_handoff_history.py
```