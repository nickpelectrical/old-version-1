# MASTER INDEX — every page, one place
Updated 2026-07-13 by Claude (VP). All page handoffs live under `HANDOFFS/pages/`.

## THE LOG LAW (applies to EVERY agent, EVERY change)
No change ships without a log entry. Before your PR:
1. Append to `HANDOFFS/pages/CHANGELOG.md` (template below) — one entry per change.
2. Append to the touched page's `frontend/HISTORY.md` or `backend/HISTORY.md`.
3. Big/architectural changes also go in `AI_LOGBOOK.md`.
**No log entry = PR bounced by Claude. Automatic.**

Entry template:
```
## YYYY-MM-DD HH:MM · <agent name> · <page>
- What: <one line>
- Files: <paths>
- Why: <one line>
- PR: <link/id>
```

## The pages
| # | Page | What it does |
|---|------|--------------|
| 01 | [01_photos](01_photos/README.md) | WHAT IT DOES — Photos / Percfect Pictures |
| 02 | [02_characters](02_characters/README.md) | WHAT IT DOES — Characters |
| 03 | [03_arena](03_arena/README.md) | WHAT IT DOES — Arena / Colosseum |
| 04 | [04_motion](04_motion/README.md) | WHAT IT DOES — Motion |
| 05 | [05_chrome](05_chrome/README.md) | WHAT IT DOES — Studio chrome / hub / library |
| 06 | [06_jobs_wallet](06_jobs_wallet/README.md) | WHAT IT DOES — Jobs / wallet / keys (shared backend) |
| 07 | [07_support](07_support/README.md) | WHAT IT DOES — Support / Vanessa |
| 08 | [08_homepage](08_homepage/README.md) | WHAT IT DOES — Marketing homepage (separate repo) |
| 09 | [09_buy_credits](09_buy_credits/README.md) | WHAT IT DOES — Buy credits / Stripe |
| 10 | [10_ops_dbox](10_ops_dbox/README.md) | WHAT IT DOES — Ops / D-box / P0 (not product UI) |
| 11 | [11_3d_stage](11_3d_stage/README.md) |  |

Related law: `HANDOFFS/09_AGENT_SYSTEM.md` (chain of command), `HANDOFFS/NO_PROMPTS.md` (untouchable prompts), `AI_LOGBOOK.md` (design locks).
