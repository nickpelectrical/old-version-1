# DAY HANDOFF — CHARACTERS (+ baseball cards)

## ⛔ TWO SHEETS — FRONTEND / BACKEND (change log at bottom of each)

| Sheet | File | What goes there |
|-------|------|-----------------|
| **Frontend** | **[02_CHARACTERS_FRONTEND.md](02_CHARACTERS_FRONTEND.md)** | `percfect_character.html`, profile JS, UI flow. **ORIGINAL CODE** at top. |
| **Backend** | **[02_CHARACTERS_BACKEND.md](02_CHARACTERS_BACKEND.md)** | `app.py` prompts, `studio_task_handlers.py`, 1:1 code. **ORIGINAL CODE** at top. |

**Law:** Anyone who touches code **appends a bold dated line at the bottom** of the right sheet with **agent # or nickname** Nick assigned.  
**Prompts:** **NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.**

---

## ⛔ THE CODE IS HERE (open these — do not ask “where is the code”)

| What | Absolute path |
|------|----------------|
| **LIVE page** | https://percfectstudios.onrender.com/studios/percfectcharacter |
| **MAIN APP UI + page JS** | `/Users/nickperc/percfectstudios/templates/percfect_character.html` |
| **Profile modal** | `/Users/nickperc/percfectstudios/templates/partials/char_profile_modal.html` |
| **Profile / roster JS** | `/Users/nickperc/percfectstudios/static/js/character_profile.js` |
| **Shop** | `/Users/nickperc/percfectstudios/templates/character_shop.html` |
| **Trading cards proto** | `/Users/nickperc/percfectstudios/templates/proto_trading_cards.html` |
| **Routes + Precision search** | `/Users/nickperc/percfectstudios/app.py` → search `percfectcharacter` |
| **Job handlers** | `/Users/nickperc/percfectstudios/studio_task_handlers.py` → `character_*` |
| **Poll JS** | `/Users/nickperc/percfectstudios/static/js/studio_jobs.js` |
| **Credits** | `/Users/nickperc/percfectstudios/credit_wallet.py` |
| **Full map (all products)** | `/Users/nickperc/percfectstudios/HANDOFFS/CODE_MAP.md` |

```bash
open /Users/nickperc/percfectstudios/templates/percfect_character.html
open /Users/nickperc/percfectstudios/HANDOFFS/02_CHARACTERS.md
```

---

**As of:** 2026-07-12  
**HEAD (session):** `8868af5` (tip) · Precision pipeline through `a1d92ad` / `ba18452` / `a389599`  
**Lane:** Characters only — not Photos, Arena, Motion, homepage, support chat  

**You own:** Characters hero, roster, generate, Percfect Precision, approve pack, refine, outfit, spin, shop, trading cards.  
**You do NOT own:** Photos multi-ref/size chips, Arena, Motion analyzer, homepage, Vanessa TTS.

**Skill:** `/percfect-characters` · always `/percfect-xai-key-silos` for image gen.

---

# PART 1 — FEATURE LIST (what everything does)

## 1.1 Product path

| Item | Truth |
|------|--------|
| URL | `/studios/percfectcharacter` |
| Main UI | **`/Users/nickperc/percfectstudios/templates/percfect_character.html`** |
| Profile | `partials/char_profile_modal.html` + `static/js/character_profile.js` (absolute paths above) |
| Shop | `templates/character_shop.html` |
| Cards proto | `templates/proto_trading_cards.html` |
| Secondary mock | `characters_live.html` |

---

## 1.2 Feature checklist (agents: know all of these)

### Build page (hero)

| # | Feature | What it does | Credits |
|---|---------|--------------|---------|
| 1 | **Gender M/F** | Required before gen / Precision | — |
| 2 | **Character name** | Label for roster (not always in AI prompt) | — |
| 3 | **Prompt / description box** | Regular gen: steers look. **Precision: only the character’s name** (for Google search; not for xAI) | — |
| 4 | **One reference photo** | Max **1** upload/paste/library still. Optional for regular gen. | +0 (ref free) |
| 5 | **Start building** | Regular generate → front shot, facing forward | **1** flat |
| 6 | **Percfect Precision** | Secret-sauce closer match for specific characters | **5** flat |
| 7 | **Precision ? tip** (user-facing) | Exact live copy — do not expose secret sauce | — |
| 8 | **Approve / Make it a character?** | Keep approved front; build L / R / about-face + path to 360 | **40** pack |
| 9 | **Optional refine** | Fix one wrong angle (user types fix only if needed) | per UI |
| 10 | **360 spin** | Turntable video of character | per spin route |
| 11 | **Roster** | Saved characters, open profile | — |
| 12 | **Outfit (profile)** | New look on **same** player card (UI says Outfit, not Version) | **10** |
| 13 | **Separate player card** | Clone active outfit → new roster entry + own 360 | **30** |
| 14 | **Square 1:1** | Final stills square; letterbox white if needed; no stretch | — |
| 15 | **object-fit contain** | Ref previews not stretched in UI | — |

### Percfect Precision (full secret-sauce pipeline)

| Step | Who sees it | What happens |
|------|-------------|--------------|
| User types name | User | Prompt box: **only the character’s name** |
| User tip (? button) | User | Vague marketing copy (below) — **no Google / seed details** |
| Pay check | User | Need **5** credits (modal if short) |
| Google/Bing search | **Secret sauce** | Query: **`a portrait of {name}`** e.g. `a portrait of super Mario` |
| First image | **Secret sauce** | First usable result rehosted |
| Hidden / imaginary ref | **Secret sauce** | Seed in memory / `seed_image_url` only — **never painted in UI ref box** |
| Auto-generate | User sees **result only** | Default one-ref character prompt + Google photo. **Name never to xAI** |
| Charge | Wallet | **5** on generate success |

**Why no name in xAI prompt:** Named / celeb / IP characters get warped, blocked, or feature-shifted. Photo-only recreate ≈ **95% proven accuracy** path.

**Precision user tip (live — keep full sentences, no dash cuts):**

> Having trouble finding your character? AI doesn’t like re-creating specific characters. We try to help recreate you a more accurate match with a **95% proven accuracy**. Type **only the character’s name** in the prompt box. We do the rest 😉 · **5 credits**

### Regular generate vs Precision

| | Regular Start building | Percfect Precision |
|--|------------------------|--------------------|
| Prompt box | Optional look text (can go to xAI) | **Name only** → Google only |
| User upload ref | Optional (1 max) | Not used |
| Google seed | No | Yes, **hidden** |
| xAI prompt | `build_character_prompt(desc, …)` | `build_character_prompt("", gender, has_image=True, num_refs=1)` only |
| Credits | 1 | 5 |

### After Approve (pack)

| # | Feature | Detail |
|---|---------|--------|
| 1 | **Front** | **Not** regenerated — `state.candidate` / approved URL is front |
| 2 | **Left** | “Same character facing left…”; ref = **approved front** |
| 3 | **Right** | Facing right; ref = approved front |
| 4 | **About-face (back)** | About-face position; ref = approved front |
| 5 | **Background** | Same plain white as approved front |
| 6 | **Never** | Original user upload as L/R/back ref; never force API stretch |

### Profile / roster

| Feature | Detail |
|---------|--------|
| **Outfits** | User-facing name; internal `v1` / `v2`… OK |
| **Original** | First look label |
| **Outfit prompt to xAI** | *wearing this new outfit only: {text}* + facing-forward front |
| **Shop / cards** | Premade shop + baseball card direction (proto) |

---

## 1.3 Hard rules

1. **One** reference photo max on Characters (Photos may have 3 — different product).  
2. Precision: prompt box → **`a portrait of {text}`** for Google only.  
3. Precision: seed is **secret sauce** — never show in UI ref box.  
4. Precision: xAI gets **default character prompt + seed photo only** — **never** the typed name.  
5. Frontend generate step **does not send** `description` when Precision + seed.  
6. Backend forces empty description for xAI when seed present.  
7. Front gen: facing forward / straightforward.  
8. After approve: L/R/about-face only; ref = approved front.  
9. Square 1:1 finals; with refs do not force `aspect_ratio` on API (letterbox).  
10. No word **CRITICAL** in image prompts.  
11. Image keys only (`XAI_API_KEYS`).  
12. User tip stays marketing-only — no Google/secret-sauce wording.

---

## 1.4 Credits

| Action | Credits |
|--------|---------|
| Start building | **1** (ref free) |
| Percfect Precision | **5** |
| Make it a character? (pack) | **40** (`CHARACTER_PACK_CREDIT_COST`) |
| New outfit | **10** |
| Separate player card + 360 | **30** |

---

## 1.5 Jobs / routes

| Job | Route |
|-----|--------|
| `character_precision_seed` | `POST /studios/percfectcharacter/precision-seed` |
| `character_one` | `POST /studios/percfectcharacter/generate-one` |
| `character_finalize` | finalize (L/R/back) |
| `character_refine` | refine one angle |
| `character_restyle` | new outfit |
| `character_split_version` | separate player card |
| spin | generate-spin / spin handlers |

---

## 1.6 Session changelog (2026-07-12)

| Area | What shipped |
|------|----------------|
| Refs | One ref only; contain preview; pass-through upload when safe |
| Square | Letterbox; no forced API aspect with refs |
| Front wording | Facing forward / straightforward |
| Pack | L/R/about-face plain language; ref = approved front |
| Outfit | UI/engine “Outfit” not Version look |
| No CRITICAL | Removed from pose prompts |
| Precision search | `a portrait of {name}` (first hit) |
| Precision gen | Photo-only default character prompt; name never to xAI |
| Precision seed | **Hidden secret sauce** — not in UI ref box |
| Precision tip | Having trouble… 95% proven accuracy… only the name… we do the rest 😉 |

---

## 1.7 Files

- `templates/percfect_character.html`  
- `templates/partials/char_profile_modal.html`  
- `static/js/character_profile.js`  
- `app.py` — character routes, `CHARACTER_*`, `find_picture_of_references`, letterbox  
- `studio_task_handlers.py` — `character_*`, `_generate_character_xai`  
- `credit_wallet.py` — costs  

---

# PART 2 — CODE AS OF 2026-07-12

## 2.1 Precision search (`app.py` → `find_picture_of_references`)

```python
# User types "super Mario" → Google/Bing:
queries = [
    f"a portrait of {text}",
    f'a portrait of "{text}"',  # fallback
]
# First usable image → rehost → seed_image_url (secret sauce)
# Engines: Google CSE (if key) → SerpAPI → Bing
```

## 2.2 Client Precision (`percfect_character.html`)

```javascript
// 1) Pay check 5 credits
// 2) POST precision-seed with description = name only (Google)
// 3) seedUrl = seed_image_url — DO NOT loadImageUrl / DO NOT show in ref box
// 4) _generateOne({
//      superAccuracy: true,
//      seedImageUrl: seedUrl,
//      searchQuery: 'a portrait of ' + name,
//      // do NOT append description on generate FormData
//    })
// MAX_REFS = 1
```

## 2.3 Backend Precision gen (`character_one` when `super_accuracy`)

```python
# description ignored for xAI when seed present
prompt = build_character_prompt("", gender, has_image=True, num_refs=1)
# image_url = Google seed only
# never append typed name to prompt
```

## 2.4 Regular gen

```python
prompt = build_character_prompt(description, gender, has_img, num_refs=1)
# optional image_file_0 / image_url_0
```

## 2.5 Square helper

```python
# _generate_character_xai:
# refs → force_aspect=False, then letterbox to 1:1 white
# no refs → aspect_ratio=1:1
```

## 2.6 Pack finalize

```python
primary = approved_front_url  # not original upload
extras = CHARACTER_POSES[1:]  # left, right, about-face only
# each edit uses primary as sole identity ref
```

## 2.7 Regression watchlist

1. Keep search = `a portrait of {name}`.  
2. Never put name in xAI Precision gen.  
3. Never show Google seed in UI ref box.  
4. Never force API 1:1 with refs (stretch).  
5. Never regen front on finalize.  
6. One ref max.  
7. Tip stays user-facing only (no secret sauce leak).  

---

## Related

- `00_COORDINATION.md` · `06_BACKEND.md` (GO scale)  
- Skill: `.grok/skills/percfect-characters/SKILL.md`  
- Photos (3 refs): `01_PHOTOS.md` — different product  

**Log session end** in `AI_LOGBOOK.md` when you change Characters.
