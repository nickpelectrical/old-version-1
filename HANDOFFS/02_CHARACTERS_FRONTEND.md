# CHARACTERS — FRONTEND HANDOFF SHEET

**Lane:** Characters UI only  
**Live:** https://percfectstudios.onrender.com/studios/percfectcharacter  
**Main file:** `/Users/nickperc/percfectstudios/templates/percfect_character.html`  
**Also:** `templates/partials/char_profile_modal.html` · `static/js/character_profile.js` · `static/js/studio_jobs.js`

---

## ⛔ LAW

1. **NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.** (Backend owns `CHARACTER_*` strings — see backend sheet.)
2. **Anyone who touches frontend code on this lane** must append a **bold, dated** line at the **bottom** of this file (CHANGE LOG).
3. Each log line includes **date** + **agent # or nickname** Nick assigned + **what changed** + **git commit** if pushed.
4. Do **not** edit rows above ORIGINAL CODE without Nick. Append only below CHANGE LOG header.

Backend sheet (separate): **[02_CHARACTERS_BACKEND.md](02_CHARACTERS_BACKEND.md)**  
Index: **[02_CHARACTERS.md](02_CHARACTERS.md)**

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `a78c336`

### Admin guard banner (top of page)

```html
{% if user and user.is_admin %}
<div class="container" style="margin-top:.75rem">
  <div class="chars-prompt-guard" role="status">
    <strong>NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.</strong>
    <span>Character prompt constants are locked. Agents do not edit — Nick changes them himself.</span>
  </div>
</div>
{% endif %}
```

### Regular generate → `generate-one` (core)

```javascript
// description box only on regular gen — NOT name field
const apiDesc = descriptionForApi(d);
if(apiDesc) fd.append('description', apiDesc);

// Precision: do NOT send description on generate (Google seed only)
fd.append('super_accuracy', '1');
// if(opts.seedImageUrl) fd.append('seed_image_url', opts.seedImageUrl);

const data = await PercfectStudioJobs.postQueued(
  '/studios/percfectcharacter/generate-one', fd, { deadlineMs: ... }
);
```

### Approve / finalize (name is roster only)

```javascript
fd.append('primary_image_url', state.candidate);
fd.append('prompt', state.prompt || '');
fd.append('name', document.getElementById('char-name').value.trim());
// name NOT sent on generate-one
```

### Layout (3-column board)

- **Left:** name · description · Start building  
- **Middle:** 4 gen slots  
- **Right:** 1 ref photo · Percfect Precision  
- **MAX_REFS = 1**

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_02_CHARACTERS_FRONTEND.md](changes/HISTORY_02_CHARACTERS_FRONTEND.md) (105 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |
| **This session** | [2026-07-13_Grok-agent_02_CHARACTERS_FE.md](changes/sessions/2026-07-13_Grok-agent_02_CHARACTERS_FE.md) |

**New agent touching this lane → create new file:** `changes/sessions/YYYY-MM-DD_YOURNAME_02_CHARACTERS_FE.md`

**2026-07-15 · Grok agent · Fix Create-another-character resetBuilder: clear refs+renderRefThumbs, 4 gen slots, wide/spin/output, detach in-flight jobs via builderEpoch, refresh credits · task `93296c80` ·** `templates/percfect_character.html`

**2026-08-12 · Grok agent · Trading Cards product page (`/studios/trading-cards`): 360 spin on bg, stats, flip, roster, Arena deep-link; Characters + base nav links; no customer GTA copy ·** `templates/trading_cards.html`, `percfect_character.html`, `base.html`

**2026-08-14 · Grok · Percfect Cards studio wired into trading-cards: frames/rarity/name/stats edit, save static 2cr + spin 5cr ·** `templates/trading_cards.html` `app.py` `124e7aa`

**2026-08-15 · Coding Grok:** Phase 1 hero card CTA after character pack — `setHeroCardCta` + deep-link `/studios/trading-cards?char=` · Cards status when arriving from builder.

**2026-09-24 · Coding Grok · Handoff §6: removed Male/Female/Other from before the prompt on Characters; gen no longer requires gender or sends it on generate-one; Name field labeled roster-only; profile card gained Other + no longer coerces unknown→female.**
