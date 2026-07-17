# QA Patrol log

Auto-appended by `scripts/qa_patrol.py`. Read-only sweeps of the live site
(`https://percfectstudios.onrender.com` by default); bugs filed as `[QA-PATROL]`
build tasks (deduped via `data/qa_patrol_state.json`). Zero generation credits.

## How to run

```bash
python3 scripts/qa_patrol.py
python3 scripts/qa_patrol.py --dry-run
python3 scripts/qa_patrol.py --json /tmp/qa_patrol.json
```

Every 2h via launchd: see `scripts/com.percfect.qa-patrol.plist.example`.

---
## 2026-07-15T17:58:45.927700+00:00
- base: `https://percfectstudios.onrender.com`
- elapsed: 21593ms
- findings: 7 (filed=0, dedupe_skip=0, dry_run=True)
- xAI keys: total=25 sample_ok=8 sample_fail=0
- watchdog: approved=4 running=3 stale_approved=0
- issues:
  - [DRY] [QA-PATROL] page status 401: library (/studios/library)
  - [DRY] [QA-PATROL] page status 401: hero_cards (/studios/hero-cards)
  - [DRY] [QA-PATROL] page status 401: buy_credits (/buy-credits)
  - [DRY] [QA-PATROL] inline fetch 404: /api/3d/characters
  - [DRY] [QA-PATROL] inline fetch 404: /api/3d/generate-character/config
  - [DRY] [QA-PATROL] inline fetch 404: /api/3d/generate-character/
  - [DRY] [QA-PATROL] inline fetch 404: /api/3d/generate-character

## 2026-07-15T18:00:04.327034+00:00
- base: `https://percfectstudios.onrender.com`
- elapsed: 24423ms
- findings: 4 (filed=4, dedupe_skip=0, dry_run=False)
- xAI keys: total=25 sample_ok=8 sample_fail=0
- watchdog: approved=1 running=4 stale_approved=0
- issues:
  - [FILED] [QA-PATROL] inline fetch 404: /api/3d/characters
  - [FILED] [QA-PATROL] inline fetch 404: /api/3d/generate-character/config
  - [FILED] [QA-PATROL] inline fetch 404: /api/3d/generate-character/
  - [FILED] [QA-PATROL] inline fetch 404: /api/3d/generate-character

## 2026-07-15T18:00:33.868354+00:00
- base: `https://percfectstudios.onrender.com`
- elapsed: 16955ms
- findings: 4 (filed=0, dedupe_skip=4, dry_run=False)
- xAI keys: total=25 sample_ok=8 sample_fail=0
- watchdog: approved=5 running=4 stale_approved=0
- issues:
  - [SKIP] [QA-PATROL] inline fetch 404: /api/3d/characters
  - [SKIP] [QA-PATROL] inline fetch 404: /api/3d/generate-character/config
  - [SKIP] [QA-PATROL] inline fetch 404: /api/3d/generate-character/
  - [SKIP] [QA-PATROL] inline fetch 404: /api/3d/generate-character

## 2026-07-17T07:58:25.170888+00:00
- base: `https://percfectstudios.onrender.com`
- elapsed: 33142ms
- findings: 0 (filed=0, dedupe_skip=0, dry_run=False)
- xAI keys: total=25 sample_ok=8 sample_fail=0
- watchdog: approved=0 running=1 stale_approved=0
- issues: none ✅

