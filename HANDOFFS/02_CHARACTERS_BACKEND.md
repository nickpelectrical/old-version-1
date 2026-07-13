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

## CHANGE LOG (append only — bold + date + agent)

*Newest at bottom. Format:*

`**YYYY-MM-DD · [agent # or nickname] · short what changed · commit`**

---

**2026-07-13 · Grok agent · Restored Jul 10 prompt + facing forward; removed bloated square/gender from prompt strings · `a537464`**

**2026-07-13 · Grok agent · Reverted crop/aspect prompt-guard edit in `generate_image_xai` (Nick: do not touch crop code) · `5cea827`**

**2026-07-13 · Grok agent · Added code comment: NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD · `a78c336`**

**2026-07-13 · Grok agent · Created this backend handoff sheet + change-log rule (split from frontend sheet) · (this commit)**