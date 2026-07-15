# Pages changelog

## 2026-07-15 — task 8: /3d character-as-player selection (requeue)

**Branch:** `fix-3d-character-select`  
**Files:** `templates/percfect_3d.html`, `routes/3d_characters.py`

### What broke / what we fixed
Nick could not cleanly pick a roster character as the player on `/3d` (iframe → stage-board / Colosseum).

Root causes addressed:
1. **Roster refresh reloaded the iframe** via `loadGlb()` at end of every `refreshRoster()` — janky and could race stage selection.
2. **401 early-return** left the default row unmarked (`is-active` never applied when logged out).
3. **No forced iframe navigation** when only the `?glb=` query changed — some mobile WebViews skip same-path query updates → dead-looking clicks.
4. **Fullscreen link** could drift from the selected stage+glb; now always rewritten from the same `stageSrc()` helper.
5. Task referenced **`/api/3d/my-characters`** but only `/api/3d/characters` existed — alias added (same handler).

### Behavior now
- Roster always lists **Default Meshy character** + **all user GLBs** from the library (deduped by `glb_url`).
- **One click** sets player GLB and reloads it on the **currently selected stage** (street board **or** Colosseum).
- Stage toggle keeps the same player GLB and reloads the new shell.
- **Fullscreen ↗** href is always `currentStage + ?glb=currentGlb`.
- Picked row is **visually marked** (`is-active`, inset accent bar, `aria-current`, “· playing” meta, status line).
- Mobile: roster buttons **min-height 48px**, `touch-action: manipulation`.

### TESTED

```bash
# Page + stages (no auth)
curl -sI https://percfectstudios.onrender.com/3d | head -n1
# expect: HTTP/2 200  (or 302→login if fully gated; local: 200)

curl -sI "https://percfectstudios.onrender.com/motion-lab/stage-board.html?glb=/motion-lab/meshy6_character.glb" | head -n1
# expect: 200

curl -sI "https://percfectstudios.onrender.com/motion-lab/colosseum-stage.html?glb=/motion-lab/meshy6_character.glb" | head -n1
# expect: 200

curl -sI https://percfectstudios.onrender.com/motion-lab/meshy6_character.glb | head -n1
# expect: 200

# API aliases (logged-out → 401/302; logged-in → 200 JSON {ok, characters})
curl -sI https://percfectstudios.onrender.com/api/3d/characters | head -n1
curl -sI https://percfectstudios.onrender.com/api/3d/my-characters | head -n1
```

**Manual desktop (logged-in):**
1. Open `/3d` — default roster row is active; iframe shows default GLB on Stage board.
2. Click every roster entry — iframe `src` becomes `{selectedStage}?glb={encodeURIComponent(glb)}`; row shows “playing”.
3. Switch to **Colosseum** — same GLB loads in colosseum-stage; active row unchanged.
4. Click another roster entry on Colosseum — character swaps inside Colosseum (not forced back to street).
5. **Open full screen ↗** — new tab URL matches current stage + glb.
6. Refresh roster — iframe does **not** hard-blink; selection mark remains.

**Manual mobile (phone / DevTools device mode):**
1. Same as above; roster buttons easy to tap (≥48px).
2. Confirm query-only glb changes still reload the iframe (forceReload path).

### Verify after merge (VP)
- Live curl status codes above.
- Screenshot: roster with `is-active` on non-default char + Colosseum stage selected + fullscreen URL bar showing `colosseum-stage.html?glb=…`.
