# DAY HANDOFF — CHARACTERS (+ baseball cards)

**As of:** 2026-07-12  
**HEAD (Characters work this session):** `f55be60` and earlier commits listed under Changes  
**Lane:** Characters only — not Photos, Arena, Motion, homepage, support chat  

**You own:** Characters hero page, roster, generate / Precision / approve pack / refine / outfit / spin, character shop, baseball/trading card presentation.  
**You do NOT own:** Photos studio size chips, Arena scenes, Motion analyzer, homepage, Vanessa TTS.

---

# PART 1 — WHAT EVERYTHING DOES (product + features)

## 1.1 Product path

| Item | Truth |
|------|--------|
| Main URL | `/studios/percfectcharacter` |
| Template | **`templates/percfect_character.html`** (live product) |
| Profile modal | `templates/partials/char_profile_modal.html` + `static/js/character_profile.js` |
| Shop | `templates/character_shop.html` |
| Trading cards prototype | `templates/proto_trading_cards.html` |
| Mock / secondary | `characters_live.html` (keep aligned if touched) |
| Skills | `/percfect-characters` · always `/percfect-xai-key-silos` for gen |

## 1.2 User flows (end-to-end)

### A. Start building (regular generate) — **1 credit flat**
1. Pick **male / female** (required).  
2. Optional: **one** reference photo only (drop / paste / library).  
3. Optional: description text. Need **photo and/or text**.  
4. **Start building** → job `character_one` (not Precision).  
5. Output = **front** shot (facing forward). User can Approve or refine.

### B. Percfect Precision — **5 credits flat** (no upload required)
**Purpose:** use a **name only to find a photo**, then generate like a normal one-ref character with **that photo only**. Never send the name to xAI.

**Prompt box = Google only. xAI never sees it.**

**Why:** Named characters in the image prompt cause xAI to warp/block. So:
- Text box → **only** builds the Google query `a portrait of {text}`
- Generate → **only** default one-ref character prompt + Google seed photo  
- Generate request **must not** include prompt-box text (client strips it; backend forces empty description when seed is present)

**Flow (as of 2026-07-12):**
1. User types name in prompt box (e.g. `super Mario`). Gender required.  
2. Credit check / pay for **5 credits**.  
3. **precision-seed:** Google/Bing `a portrait of super Mario` → first usable image. No charge.  
4. Seed is **secret sauce** — imaginary/hidden ref only (`seed_image_url` in the job).  
   **Never show** in the frontend reference box or explain the Google fetch to the user.  
5. **generate-one** `super_accuracy=1` + `seed_image_url` only (no `description`).  
   xAI gets: default `CHARACTER_IMAGE_PROMPT` + that photo. **Charge 5**.  
6. User sees the **generated front** only (not the Google still).

**Do not** send user upload on Precision.  
**Do not** pass prompt-box text to generate-one / xAI.  
**Do not** paint the Google seed into the visible ref UI (secret sauce).  
**Do not** put engine/search wording in the user-facing tip — keep it vague.

### C. Approve → pack (L / R / about-face) + spin
1. User clicks **Make it a character?** (pack cost, currently **40** including spin path).  
2. **Front is NOT regenerated** — approved front is kept.  
3. Server generates **only 3 angles** from `CHARACTER_POSES[1:]`: **left, right, back (about-face)**.  
4. **Reference for those edits = approved front still only** (not the original upload).  
5. Then 360 spin as separate job when requested.

### D. Optional refine
Only if a shot is wrong. User types a **fix** (not required for facing forward — front facing is automatic on gen).  
Refines one angle; optional re-spin.

### E. New outfit (profile — user-facing name is **Outfit**, not “Version”)
Same player card, new clothing/look. **10 credits**. Rebuilds front + L/R/back.  
Internal IDs still `v1`, `v2`… UI says **Original** / outfit labels.  
Prompt: *wearing this new outfit only: {user text}* + facing-forward front.

### F. Separate player card
Clone active outfit to a new roster character + own 360. **30 credits**.

## 1.3 Rules (hard product law)

| Rule | Detail |
|------|--------|
| **Refs** | **One** reference photo max on Characters page |
| **Square** | Final character stills are **1:1** — with refs: no forced API aspect (avoids stretch); letterbox pad white after |
| **No CRITICAL** | Never put the word `CRITICAL` in image prompts |
| **Front** | Full front view, facing forward, character facing straightforward at the camera |
| **After approve** | L/R/about-face only; ref = **approved front** |
| **Precision search** | Prompt box → Google only: `a portrait of {text}`; first result = ref |
| **Precision generate** | **Normal ref-only character prompt**; **never** include name/prompt box in xAI call |
| **Keys** | Image pool only (`XAI_API_KEYS`) — never chat/TTS keys |
| **Credits** | Unified wallet; server is source of truth |

## 1.4 Credits snapshot

| Action | Credits |
|--------|---------|
| Start building (regular) | **1** flat (ref free) |
| Percfect Precision | **5** flat (search + gen) |
| Pack approve (angles + path to spin) | **40** pack (see `CHARACTER_PACK_CREDIT_COST`) |
| New outfit | **10** |
| Separate player card + 360 | **30** |
| Refine / re-spin bits | see UI + handlers |

## 1.5 Job kinds (Characters)

| Job | Route / trigger |
|-----|-----------------|
| `character_precision_seed` | `POST /studios/percfectcharacter/precision-seed` |
| `character_one` | `POST /studios/percfectcharacter/generate-one` |
| `character_finalize` | Approve pack — L/R/back |
| `character_refine` | Fix one angle |
| `character_restyle` | New outfit |
| `character_split_version` | Separate player card |
| spin | `generate-spin` / spin handlers |

## 1.6 Changes made (this session — 2026-07-12)

| When / commit (approx) | What |
|------------------------|------|
| Stretch / upload | Pass-through refs when safe; no forced stretch on Photos edits; Characters letterbox square |
| `3b199f3` / `9c3240c` | Character square without API stretch on refs; letterbox |
| `6b04da5` | **One reference only** (UI + API hard cap) |
| `9a58cad` / `3db69c7` | Front facing-forward wording; refine is **optional fix only** |
| `718197f` | UI/engine: **Outfit** not “Version look” |
| `1890c02` | L/R/about-face plain language prompts |
| `da06141` | Pack refs = **approved front** only |
| `06dc01a` | Removed `CRITICAL` from prompts |
| `1dae53f` | Briefly tried `picture of` (early Super accuracy string) |
| `1b132d5` / later | Precision: no upload — web seed; **Google query = a portrait of "{prompt}"** |
| `f55be60` | Precision: **fetch → insert ref slot → auto-generate** after 5-credit pay check |

## 1.7 Files you may touch

- `templates/percfect_character.html`
- `templates/partials/char_profile_modal.html`
- `static/js/character_profile.js`
- `templates/characters_live.html` (secondary)
- `templates/proto_trading_cards.html` / shop
- `app.py` — **only** `/studios/percfectcharacter/*` + character prompt constants + `find_picture_of_*` / letterbox helpers used by characters
- `studio_task_handlers.py` — `character_*` + `_generate_character_xai` only
- `credit_wallet.py` — character costs only if needed

## 1.8 Do / Do NOT

**Do:** hero UX, roster, outfits, Precision, pack angles, cards, credit UI aligned with server.  
**Do NOT:** redesign Photos/Arena; mix keys; force multi-ref on Characters; put `CRITICAL` in prompts; use original upload as L/R/back ref after approve.

## 1.9 Done checklist

- [ ] Scope stayed Characters-only  
- [ ] Logbook / this handoff still accurate  
- [ ] Nick can test `/studios/percfectcharacter` (regular gen, Precision, approve L/R/back, outfit)  

---

# PART 2 — CODE AS OF 2026-07-12

How to implement / where the truth lives. Snippets are the **live patterns** — full text is in the files.

## 2.1 Routes (`app.py`)

```
POST /studios/percfectcharacter/precision-seed   → job character_precision_seed
POST /studios/percfectcharacter/generate-one     → job character_one
POST /studios/percfectcharacter/finalize         → job character_finalize
POST /studios/percfectcharacter/restyle          → outfit (character_restyle)
POST /studios/percfectcharacter/…                → refine / split / spin
```

**generate-one payload highlights:**
- Regular: `image_file_0` or `image_url_0` (max 1), `description`, `gender`
- Precision: `super_accuracy=1`, `description`, optional `seed_image_url` + `search_query` (skip re-search)

## 2.2 Web search queries (Precision) — `find_picture_of_references`

```python
# app.py — product Google/Bing query
# User types "super Mario" → search: a portrait of super Mario
queries = [
    f"a portrait of {text}",
    f'a portrait of "{text}"',  # quoted fallback
]
# First usable image result → rehost → ref slot → generate
# Engines: Google CSE (if AIza key) → SerpAPI → Bing Images HTML
```

## 2.3 Client Precision flow (`percfect_character.html`)

```javascript
// After 5-credit pay check:
// 1) precision-seed → seed_image_url
// 2) clearPhoto(); loadImageUrl(seedUrl, { preferredSlot: 0, force: true });
// 3) _generateOne({ superAccuracy: true, seedImageUrl, searchQuery, skipPrecisionSeed: true })
// MAX_REFS = 1
```

## 2.4 Square gen helper — `_generate_character_xai` (`studio_task_handlers.py`)

```python
CHARACTER_ASPECT = "1:1"
# With refs: force_aspect=False (no API stretch), then letterbox to square
# Text-only: aspect_ratio=1:1 force_aspect=True
# Always append square pad guard (never stretch subject)
```

## 2.5 Engine prompts (`app.py` constants)

**Text-only suffix:** full front view, facing forward, character facing straightforward…  
**1 ref image:** `CHARACTER_IMAGE_PROMPT` (same facing-forward + white bg 3D)  
**Precision rebuild:** same as normal 1-ref gen (`CHARACTER_IMAGE_PROMPT` / `build_character_prompt("", …)`).  
  Typed name used **only** for Google search — **never** in the xAI prompt.  

**Spin:** `CHARACTER_SPIN_PROMPT`  
**Outfit restyle:** *wearing this new outfit only: {change}* + facing-forward front  

**After approve — only L / R / about-face** (`pose_edit_prompt`):

```python
# Ref = approved front (not original upload)
# "Show the EXACT same character facing left|facing right|in an about-face position"
# "same plain white background as the approved front"
# extras = CHARACTER_POSES[1:]  # skip front
```

**Front pose string (first gen only):**
```
full front view, facing forward, character facing straightforward at the camera, ...
```

## 2.6 Pack finalize (`character_finalize`)

```python
primary = payload["primary_image_url"]  # approved front from client state.candidate
extras = a.CHARACTER_POSES[1:]         # left, right, back only
# each: _generate_character_xai(pose_edit_prompt(desc), image_url=primary)
images = [primary] + left_right_back
```

## 2.7 Job kinds to register

Must appear in `studio_task_handlers.kinds()`:
- `character_precision_seed`
- `character_one`
- `character_finalize`
- `character_refine`
- `character_restyle`
- `character_split_version`
- (+ spin as wired)

## 2.8 Key file map (quick)

| Concern | Location |
|---------|----------|
| UI + Precision JS | `templates/percfect_character.html` |
| Outfit UI labels | `char_profile_modal.html`, `character_profile.js` |
| Prompts / poses / search | `app.py` (`CHARACTER_*`, `pose_edit_prompt`, `find_picture_of_references`) |
| Jobs | `studio_task_handlers.py` |
| Letterbox square | `app.py` `_letterbox_url_to_square` |
| Costs | `credit_wallet.py` + pack constants in `app.py` |

## 2.9 Regression watchlist

1. **Never** change search away from `a portrait of {prompt}` without Nick.  
2. **Precision gen: never put the typed name/prompt into xAI** — photo only (else warp/block).  
3. **Never** force `aspect_ratio=1:1` on API when a reference image is present (stretch).  
4. **Never** generate front again on finalize — only L/R/back from approved front.  
5. **Never** use original upload as L/R/back ref after approve.  
6. Precision must **insert seed into ref slot** then generate with normal one-ref prompt.  
7. One ref only on Characters.

---

## Related handoffs / skills

- Coordination: `00_COORDINATION.md`  
- Backend / GO scale: `06_BACKEND.md`  
- Skill: `.grok/skills/percfect-characters/SKILL.md` (update when product rules change)  
- Photos lane (3 refs, Auto size): `01_PHOTOS.md` — **different** product  

**Log end of session** in `AI_LOGBOOK.md` when you change Characters.
