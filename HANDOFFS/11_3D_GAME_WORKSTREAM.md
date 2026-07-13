# 3D / GAME WORKSTREAM — dedicated agent owner
VP-assigned. One agent owns this whole lane so it stops falling through the cracks.
Continue from existing work — do NOT restart. Everything below already has a foundation.

## What exists to build ON (not from scratch)
- Motion: HANDOFFS/04_MOTION*.md + HANDOFFS/pages/04_motion/ (backend + frontend CURRENT +
  full history). templates/percfectmotion.html is live. Pick up where the last motion dev left off.
- 3D stage: prototypes/stage-board.html (three.js board, orbit/zoom, ?glb= character, ?glb2=
  second character, ?stage= environment GLB), served admin-only at /proto/stage-board.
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
