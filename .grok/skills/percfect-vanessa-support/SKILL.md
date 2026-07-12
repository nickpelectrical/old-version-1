---
name: percfect-vanessa-support
description: >
  Percfect admin companions and support agents: Vanessa (PA + Talk), Mira, Sal,
  Ashley, and Ara/Eve TTS. Browser STT, admin-only gates, dedicated chat keys,
  separate TTS key. Use when Nick says Vanessa, Mira, Sal, Ashley, voice, TTS,
  Ara, Eve, mic, Talk, Speak, support chat, personal assistant, or runs
  /percfect-vanessa-support. Never use image keys for chat or TTS.
---

# Percfect Vanessa + support agents

## Who is who

| Agent | Job | Auth env | Notes |
|-------|-----|----------|--------|
| **Vanessa** | Admin personal assistant (chat + voice UI) | `XAI_VANESSA_API_KEY` | Admin-only; Nick-facing |
| **Mira** | Admin companion chat | `XAI_MIRA_API_KEY` | Admin-only |
| **Sal** | Debug / coding architect agent | `XAI_SAL_API_KEY` or `XAI_DEBUG_SUPPORT_API_KEY` | Briefs BUILD_TASK; knows repo |
| **Ashley** | Customer-facing support | `XAI_ASHLEY_API_KEY` or `XAI_USER_SUPPORT_API_KEY` | Non-admin support path |
| **Ara / Eve TTS** | Spoken replies only | `XAI_TTS_API_KEY` | Not chat; not image |

Resolution: `app.py` → `_support_agent_key(role)`. **No cross-person fallthrough. No image pool.**

## Admin-only

- Vanessa/Mira must **not** mount or answer for non-admins (404 / hide UI).
- Check `is_admin` / session-info when wiring homepage or studio chrome.
- Public users get Ashley (user support), not Vanessa.

## Voice stack

| Piece | Implementation |
|-------|----------------|
| **STT** | Browser `SpeechRecognition` in `static/js/vanessa_voice.js` (and related) |
| **Mic bug** | Must start recognition **synchronously on user gesture**. Do not `await getUserMedia` before `rec.start()` — that broke mic before. |
| **TTS** | Server `/studios/support/tts` (or support TTS route) with **only** `XAI_TTS_API_KEY` |
| **Dual TTS** | Prefer **one** cloud Ara path; do not stack cloud + browser speak (robotic double voice). |
| **Avatar** | Optional portrait under `static/assets/companions/` — not required for voice to work |

## UI files

- `static/js/vanessa_voice.js`
- `static/js/vanessa_popup.js`
- `static/css/vanessa_popup.css` (if present)
- `templates/partials/vanessa_popup.html`
- Support pages under `/support`, `/studios/support`, etc.

**Layout:** Vanessa FAB **bottom-left** so user library 📚 can stay **bottom-right** (do not cover character pop-outs / library).

## Chat models

- Vanessa Fast/Smart and Mira model env vars (e.g. `XAI_VANESSA_MODEL_*`, `XAI_MIRA_MODEL`) — text only, on **person keys**.
- Prefer Responses API path used by support agents in `app.py`.
- Sal gets site knowledge via `sal_site_knowledge.py` (AI_START_HERE + AI_LOGBOOK snippets).

## Hard rules

1. Chat key ≠ TTS key ≠ image key. See skill **`percfect-xai-key-silos`**.
2. Do not fix “slow photos” by putting Vanessa on `XAI_API_KEYS`.
3. Do not fix “broken voice” by pointing TTS at the image pool.
4. If chat/voice fails: check **Render** has person + TTS envs set (local `.env` often missing them).
5. Log changes in `AI_LOGBOOK.md`.

## Render env checklist (voice/chat)

```text
XAI_VANESSA_API_KEY=
XAI_MIRA_API_KEY=
XAI_TTS_API_KEY=
XAI_SAL_API_KEY=          # or XAI_DEBUG_SUPPORT_API_KEY
XAI_ASHLEY_API_KEY=       # or XAI_USER_SUPPORT_API_KEY
# Image stays separate:
XAI_API_KEYS=             # media only
```

## Smoke ideas

- Admin session: Vanessa panel opens; non-admin: no Vanessa.
- Mic: user gesture → listening state without silent fail.
- Speak: TTS returns audio; single playback path.
- Chat reply with Vanessa Fast vs Smart if both wired.

## Related

- `percfect-xai-key-silos` — keys
- `percfect-studio-photos` — image gen (do not conflate)
- `SESSION_HANDOFF_2026-07-12.md` — session context
- `GROK_AGENT_REPORTS.md` — agent failure reports for Grok Build
