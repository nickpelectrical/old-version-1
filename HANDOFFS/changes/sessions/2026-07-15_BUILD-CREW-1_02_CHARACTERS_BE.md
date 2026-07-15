# BUILD CREW 1 — Characters BE — task #6 (2026-07-15)

**Task:** REQUEUE P1: Characters 1:1 warp + slow 4-shot + 360 spin always fails  
**Branch:** `build-crew-1/task-6-characters-1-1-spin`  
**PR:** (opened after this session file)

## Changes
1. **BUG1 warp:** `_generate_character_xai` letterboxes INPUT refs to square before `force_aspect=1:1` edit; `generate_character_shots` same + force 1:1.
2. **BUG2 speed:** `generate_character_shots` multi-key ThreadPool (finalize was already parallel).
3. **BUG3 spin:** `handle_spin` + split-version use `_fresh_media_key()` (not job photo key); log real xAI errors; `generate_video_xai` logs submit failures.

## Not touched
- CHARACTER_* prompt strings / `build_character_prompt`
- landing_live / hub_live / Stripe / credit_wallet pricing / env / workflows
- Photos `generate_image_xai` default (force_aspect still False)
