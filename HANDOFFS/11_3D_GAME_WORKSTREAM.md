# 3D / GAME WORKSTREAM — dedicated agent owner
VP-assigned. One agent owns this whole lane so it stops falling through the cracks.
Continue from existing work — do NOT restart. Everything below already has a foundation.

## What exists to build ON (not from scratch)
- Motion: HANDOFFS/04_MOTION*.md + HANDOFFS/pages/04_motion/ (backend + frontend CURRENT +
  full history). templates/percfectmotion.html is live. Pick up where the last motion dev left off.
- 3D stage: prototypes/stage-board.html (three.js board, orbit/zoom, ?glb= character, ?glb2=
  second character, ?stage= environment GLB, **?env=city_street** photo shell), served admin-only at /proto/stage-board.
  **City street shell (2026-07-13):** `/proto/city-street-stage` + `static/js/percfect_city_street_stage.js` +
  `static/stage/city_street_stage.json` + `static/stage/backgrounds/city_street_day.jpg` —
  floor (asphalt) + L/R building walls + skyline back + world grid (Y=0).
  HANDOFFS/pages/11_3d_stage/ has the prior handoff.
- Spin studio: prototypes/spin-studio.html (/proto/spin-studio) — dead-center 360 turntable,
  white-bg toggle, for free spin capture.
- Card system: templates/proto_card_lab.html (/proto/card-lab) — front (white-keyed 360 spin
  over swappable background, stats, rarity frame, logo corner, serial) + flippable back
  (description + 3 abilities incl. one owner-only hidden). This is the hero-card foundation.

## The build order (this agent owns all of it)
1. **MOTION — continue.** Resume from the 04_motion handoffs; finish what the last dev left.
2. **3D STAGE — build out.** Promote stage-board prototype toward a real stage: load a
   character + a stage GLB, feet on floor, orbit; wire to the roster.
3. **HERO CARD PAGE.** Turn the Card Lab prototype into the real hero-cards page: pull a
   user's roster character, render the 3D/spin card with logo in the corner, stats on front,
   description + abilities on the back.
4. **ENCRYPTION / SIGNED SERIALS.** Each published card gets a server-signed serial
   (card id + mint number signed with the app secret) — forgery-proof provenance. Nick has
   a signed-fingerprint file started; continue from it.
5. **BATCH / PACKS.** Random pack-opening (shuffle animation, foil reveal on rares), rarity
   tiers by mint count, credits buy packs. **Publish the odds on the pack page** (loot-box
   compliance). Free starter deck as a hook.
6. **SELF-CARD PUBLISH.** Pay to put your own character on a published, playable card.

## Rules
- PRs only, VP reviews, CHANGELOG entries. Never touch blocklist (09_AGENT_SYSTEM.md).
- Card visual style follows Nick's GTA/Rockstar references (name plate, framed portrait,
  chunky stat bars). Logo = the yellow graffiti crowned-P, corner of every card.
- 3D generation uses Meshy (GLB). Keep files under prototypes/ or a stage/ assets dir.

## UPDATE (VP, per Nick) — dedicated subpage + two coordinated sub-agents
**Page-weight rule:** ALL heavy 3D (three.js, character GLBs ~12MB, stage GLBs) lives on a
DEDICATED subpage — `/studios/3d-games` (or /games) — NOT on the homepage or studio pages.
Assets lazy-load only when that page opens. Main pages must stay light in MB. This is the
whole point: stop jamming heavy 3D into pages that don't need it.

**Two agents, working together:**
- AGENT A — MOTION / SKELETAL OVERLAYS: continue motion where it left off = skeletal motion
  overlay/tracking on the performance. This is the resume point.
- AGENT B — STAGE LAYOUTS: curate/build PRESET stages that are LIGHTWEIGHT (small GLB
  footprint) so they don't bloat the page. Feed them to the 3D-games subpage.
They coordinate: B's preset stages load into the same 3D-games page A's motion/character
work renders in.
