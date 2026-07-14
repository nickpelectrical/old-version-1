# SUPPORT AGENCY — BACKEND HANDOFF SHEET

**Lane:** Support chat routes, TTS, agent keys, Sal/Ashley escalation  
**Files:** `app.py` (support routes) · `sal_site_knowledge.py` · `support_encoding.py` · `support_escalations.py`

**Parent:** [07_SUPPORT_AGENCY.md](07_SUPPORT_AGENCY.md) · **Frontend:** [07_SUPPORT_FRONTEND.md](07_SUPPORT_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches Support **backend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.  
**Never** use image keys for chat/TTS.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Key silos

```python
_support_agent_key("vanessa") → XAI_VANESSA_API_KEY
_support_agent_key("mira")    → XAI_MIRA_API_KEY
_support_agent_key("sal")     → XAI_SAL_API_KEY / debug key
_support_agent_key("ashley")  → XAI_ASHLEY_API_KEY
# TTS route → XAI_TTS_API_KEY only
```

### Chat path

```python
# xAI /v1/responses — grok-4.3 + tools (Sal debug path)
# ALWAYS parse body as UTF-8:
#   data = json.loads(resp.content.decode("utf-8"))
#   reply = ensure_utf8_text(reply)  # support_encoding.py
```

### Routes (anchors)

```text
/studios/support/chat
/studios/support/tts
Admin-only gates on Vanessa/Mira endpoints
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_07_SUPPORT_BACKEND](changes/HISTORY_07_SUPPORT_BACKEND.md) (359 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_07_SUPPORT_BE.md`

---

**2026-07-14 · grok-build · Fix Ashley support-chat mojibake: add `support_encoding.ensure_utf8_text`, apply on escalation store/read + Support UI display; document app.py UTF-8 parse for xAI body. ·** `support_encoding.py` · `support_escalations.py` · `templates/support.html`
