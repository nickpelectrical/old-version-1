# VP STANDING ORDERS — read this when Claude is on break
Claude (VP) runs in 5-hour usage windows. When he's away, THIS is the reference.
Updated: 2026-07-13 by Claude.

## While the VP is away
- **Allowed:** work items already queued in build-tasks; fixes with a CHANGELOG entry, as PRs only.
- **NOT allowed:** merging to main, touching the blocklist (09_AGENT_SYSTEM.md rule 3),
  deploys, posting, price/prompt changes. Stack PRs and WAIT for review.
- If unsure → stop and leave a note in HANDOFFS/pages/CHANGELOG.md instead of guessing.

## Current state (2026-07-13 evening)
- percfectai.com still points at Vercel; Render-direct is READY. Nick must flip GoDaddy DNS:
  A @ → 216.24.57.1 · CNAME www → percfectstudios.onrender.com. After the flip the
  /terms /privacy /support /about /help /disclaimer 404s fix themselves.
- Design LOCKED on homepage (landing_live.html) + studios hub (hub_live.html). Do not touch.
- Card Lab prototype: /proto/card-lab (public). Spin Studio: /proto/spin-studio (admin).
  3D stage board: /proto/stage-board (admin). All working.
- GROK_BUILD_BRIDGE_TOKEN is set in Render env but NOT ACTIVE until the next deploy
  (Nick paused the deploy). First deploy after this note activates the live build queue.
- Grok's uncommitted local work (app.py /api/lab/* routes, percfectmotion.html lab section,
  telegram bot changes) is intentionally UNSHIPPED. Lab routes need admin gating before commit.

## Open items waiting on Nick
1. GoDaddy DNS flip (biggest win, 2 minutes)
2. Real logo file → ~/Downloads (current site logo is a stand-in Claude generated — replace with Nick's art)
3. First Meshy stage GLB → ~/Downloads → Claude mounts it on the board
4. Clean "GTA couple in car" image → Photos studio card

## Known bugs queue (good VP-approved tasks if idle)
- Ashley support-chat replies contain mojibake (UTF-8 decoded wrong somewhere in
  support_chat pipeline — em-dashes arrive as Ã¢â‚¬â€). Fix as PR.
- /api/lab/* + /proto/dual-agent-fight drafts must get the admin gate
  (copy the pattern from proto_stage_board in app.py) BEFORE any commit.
- requirements.txt: confirm numpy + opencv-python-headless are pinned (local venv needed
  manual install for picture_percfect.py — Render may be one deploy away from the same crash).
