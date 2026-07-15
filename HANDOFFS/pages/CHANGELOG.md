# Pages / stage CHANGELOG

## 2026-07-15 — /3d character locomotion (task 90d906ef)

**Agent:** Grok Build  
**Branch intent:** `3d-character-locomotion`  
**Scope:** Additive movement layer on existing stages — no routes deleted, Motion untouched.

### Files
- `prototypes/stage-board.html` — WASD/arrows + virtual joystick; camera-relative walk; feet Y locked from `fitMeshToStage` (`charFloorY`); optional walk/idle clips; auto-spin removed when character loaded; soft board bounds.
- `prototypes/colosseum-stage.html` — same locomotion layer; arena radius clamp; plant feet via box.min.y (no y=0 overwrite).

### TESTED (required)
**Desktop keys**
1. Open `/motion-lab/stage-board.html?glb=/motion-lab/meshy6_character.glb` (or `/3d` iframe).
2. Hold W/A/S/D or arrows → character translates on XZ only; `position.y` stays at post-fit floor; faces move dir.
3. Release → stops; idle clip if GLB has one, else freeze/slide stop.
4. Orbit drag + scroll still work; camera target eases toward character while walking.

**Mobile joystick**
1. Same URL on phone (or DevTools device mode).
2. Drag bottom-left joystick → walk; release stick → stop.
3. Joystick is separate from canvas so orbit does not steal the drag.

**Colosseum**
1. Open `/motion-lab/colosseum-stage.html?glb=/motion-lab/meshy6_character.glb` (or Stage switcher on `/3d`).
2. Joystick + WASD walk on sand; stays inside ~radius 32; feet on floor.

**Roster / any GLB**
1. From `/3d`, pick default or roster character → iframe reloads `?glb=` → locomotion re-inits on load.

**Regression**
- Do not set `meshRoot.position.y = 0` after fit (comment preserved in stage-board).
- Existing fight-board UI, McLaren, orbit, generate panel unchanged in purpose.

### Not done / follow-ups
- Animation polish if Meshy GLB clip names differ (heuristics cover walk/idle/run).
- VP live re-verify on percfectstudios.onrender.com after merge.
