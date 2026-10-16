# CHARACTERS — BACKEND HANDOFF SHEET

**Lane:** Characters API / prompts / jobs only  
**Files:** `/Users/nickperc/percfectstudios/app.py` · `/Users/nickperc/percfectstudios/studio_task_handlers.py`  
**Live:** https://percfectstudios.onrender.com/studios/percfectcharacter

---

## ⛔ LAW

1. **NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.**
2. **Nick changes prompt constants and crop/letterbox (1:1) code himself.** Agents do not edit `CHARACTER_*`, `build_character_prompt`, `_generate_character_xai`, `_letterbox_url_to_square`, or `generate_image_xai` crop/aspect paths without Nick.
3. **Anyone who touches backend code on this lane** must append a **bold, dated** line at the **bottom** of this file (CHANGE LOG) with **agent # or nickname** Nick assigned.
4. Do **not** edit ORIGINAL CODE block without Nick. Append only below CHANGE LOG.

Frontend sheet (separate): **[02_CHARACTERS_FRONTEND.md](02_CHARACTERS_FRONTEND.md)**

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `a78c336`

### Prompt constants (`app.py`)

```python
# **NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.**
CHARACTER_TEXT_SUFFIX = (
    ", full body view, facing forward, casual standing pose, plain white background, "
    "high quality 3D animated Pixar-style character, smooth shading, "
    "professional 3D render, clean character design"
)

CHARACTER_IMAGE_PROMPT = (
    "Transform the character into a clean, high-quality, 3D-style illustration on a "
    "pure white background. Full front view, facing forward. Show full body, standing "
    "straight in casual pose. Keep the exact face, hairstyle, clothing, colors, and "
    "proportions as the original character. High detail, sharp lines, consistent "
    "lighting, no distortion. Full body, professional character design like a modern "
    "animated video game render."
)
```

### `build_character_prompt` — no gender in prompt text

```python
def build_character_prompt(description, gender, has_image, num_refs=0):
    # gender param kept for roster/routes only — NOT appended to xAI prompt
    ...
    return (base or "a character") + CHARACTER_TEXT_SUFFIX
```

### 1:1 in CODE only (`studio_task_handlers.py`)

```python
CHARACTER_ASPECT = "1:1"

def _generate_character_xai(a, prompt, image_url=None, image_urls=None, api_key=None):
    kw = {"aspect_ratio": CHARACTER_ASPECT, "force_aspect": True, "api_key": api_key}
    ...
    squared = a._letterbox_url_to_square(raw_url)  # post pad — no stretch
```

### Regular `character_one` path

```python
prompt = a.build_character_prompt(description, gender, has_img, num_refs=n)
r = _generate_character_xai(a, prompt, image_url=source_image, api_key=mk)
```

### Precision `character_one` — name never to xAI

```python
prompt = CHARACTER_SUPER_ACCURACY_PROMPT  # or build_character_prompt("", gender, has_image=True, num_refs=1)
# description cleared for xAI when super_accuracy + seed
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_02_CHARACTERS_BACKEND.md](changes/HISTORY_02_CHARACTERS_BACKEND.md) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |
| **This session** | [2026-07-13_Grok-agent_02_CHARACTERS_BE.md](changes/sessions/2026-07-13_Grok-agent_02_CHARACTERS_BE.md) |

**New agent touching this lane → create new file:** `changes/sessions/YYYY-MM-DD_YOURNAME_02_CHARACTERS_BE.md`
**2026-08-12 · Grok agent · trading-cards route → product template; hero-cards redirect; character_card_stats + Arena stats flavor in arena_generate; strip GTA from customer API messages ·** `app.py`

**2026-08-14 · Grok · export-static / export-spin endpoints + card composite · CARD_STATIC=2 CARD_SPIN=5 ·** `app.py` `124e7aa`

**2026-08-15 · grok · Nick: fill-frame stills + in-place 360 (no walk-up)** · `app.py` CHARACTER_* + spin soft-retry · `percfect_character.html` cover tiles

---

## PERCFECT PRECISION — PRODUCT CONTRACT (do not "improve")

**Nick (2026-08-15):** Users **never** see the Google still, never see “search”, never see sauce. **Magic only.**

1. User types **character name** only → **Percfect Precision**.
2. Server (secret): Google Images query **A portrait of {name}** → **first result** = seed.
3. Client keeps seed **in memory only** — **NEVER** `loadImageUrl` / never paint the ref box.
4. Auto-generate first shot with seed. UI: “Percfect Precision…” / “Creating…” only.
5. Typed name = Google only. xAI gets photo + Nick’s SUPER_ACCURACY constant — agents never edit that string.
6. **FORBIDDEN:** showing Google ref in the UI, naming Google/search to the user, or editing CHARACTER_*.

**CHANGE LOG**
**2026-09-24 · Coding Grok · Handoff §6/§7: no name/gender in character xAI prompts (`build_character_prompt` ignores gender + strips echo phrases; `character_one` passes `""` gender); default image model `grok-imagine-image-2.0` (`xai_keys.image_model_ids`, max 3 refs enforced in `generate_image_xai`); Discord no longer copies roster name into gen description.**
**2026-09-16 · grok · Precision Google query is exactly `A portrait of {name}`; first CSE image is the hidden seed. No CHARACTER_* text edited.**
**2026-08-15 · grok · Precision is magic: hidden seed (user never sees Google). No CHARACTER_* text edited.**

**2026-10-15 · Claude (Opus 4.8) · Character pack 4 poses: 2nd/3rd/4th stills are now left/back/right snapped from the 360 via ffmpeg at 1.5s/3.0s/4.5s (¼/½/¾ of spin) — no xAI, no credits. Dropped OpenCV + the silent primary×4 fallback that shipped four fronts. `studio_task_handlers.py` `_snapshot_angles_from_spin_video` + `handle_character_pack`. No CHARACTER_*/prompt edits.**
