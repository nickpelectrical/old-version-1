# SESSION — Grok agent — 02_CHARACTERS_FE — 2026-07-15

**Agent:** Grok agent  
**Lane:** Characters frontend  
**Task:** `93296c80-89a4-4a3c-8d1c-1d8d8b77af8e` — Create-another-character button does not reset the builder

---

**2026-07-15 · Fix resetBuilder() for single-ref + pack shots era**

- Root cause: `resetBuilder()` predated `state.refs` / `renderRefThumbs` and the 4-slot pack grid; it only cleared candidate/prompt/photo partially and left gen slots, wide stage, spin video, and final-grid painted.
- Fix: full clean first-visit reset — `builderEpoch++` to detach in-flight generate/approve/spin/refine; `clearPhoto()` + `paintGenSlotsFromState()` after nulling shots/candidate; `setWideStill(null)` + clear `#final-spin`; hide review/final/refine/edit/errors; `refreshCredits()` + `updateGenCostUI()`.
- Epoch guards added after awaits in `_generateOne`, `_approveOne`, `runCharacterSpin`, `_superAccuracyRegen`, `applyRefine` so late poll results cannot repopulate a cleared builder.
- File: `templates/percfect_character.html` only (no routes deleted).

**TESTED (zero-credit stub):**
1. Stubbed pack state in console (`state.shots` length 4, `state.candidate`, filled gen slots + wide still).
2. Called `resetBuilder()`.
3. Verified: `#ref-slots` no `.has-ref`, gen slots 0–3 empty (no `.filled`, no img src), wide no media, spin no src, sections hidden, `state.refs=[null]`, `shots/candidate/savedId` null, `mode==='describe'`, `builderEpoch` incremented.
