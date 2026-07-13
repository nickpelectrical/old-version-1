# SUPPORT AGENCY — FRONTEND HANDOFF SHEET

**Lane:** Vanessa, Mira, mic, Talk UI, support pages  
**Files:** `static/js/vanessa_voice.js` · `vanessa_popup.js` · `templates/support.html` · `partials/vanessa_popup.html`

**Parent:** [07_SUPPORT_AGENCY.md](07_SUPPORT_AGENCY.md) · **Backend:** [07_SUPPORT_BACKEND.md](07_SUPPORT_BACKEND.md)

---

## ⛔ LAW

Anyone who touches Support **frontend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Agents (UI only)

| UI | Who |
|----|-----|
| Vanessa FAB + popup | Admin PA |
| Mira | Admin companion |
| Support page | Ashley (customer) |

### STT rule

```javascript
// SpeechRecognition.start() on SAME user gesture as mic click — no await gap before start()
```

### TTS rule

```javascript
// Single path: POST /studios/support/tts — no dual browser+cloud speak
```

### Admin gate

```text
Non-admin: Vanessa/Mira hidden — 404 on support API
```

### Files

| File | Role |
|------|------|
| `vanessa_voice.js` | Mic, Talk, Speak |
| `vanessa_popup.js` | Admin popup |
| `support.html` | Support chat page |

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_07_SUPPORT_FRONTEND](changes/HISTORY_07_SUPPORT_FRONTEND.md) (24 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_07_SUPPORT_FE.md`
