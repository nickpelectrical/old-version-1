# DAY HANDOFF — SUPPORT AGENCY ONLY

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.



## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[07_SUPPORT_FRONTEND.md](07_SUPPORT_FRONTEND.md)** — original code top · [git history](changes/HISTORY_07_SUPPORT_FRONTEND) |
| **Backend** | **[07_SUPPORT_BACKEND.md](07_SUPPORT_BACKEND.md)** — original code top · [git history](changes/HISTORY_07_SUPPORT_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** Vanessa, Mira, Sal, Ashley, TTS (Ara/Eve), mic/STT, support pages, admin gates.  
**You do NOT own:** Photos/Characters generate, Arena, Motion, homepage, image key pool.

---

## Skills

- `/percfect-vanessa-support` (primary)
- `/percfect-support-agency` (if present — same lane)
- `/percfect-xai-key-silos` **required**

---

## Who is who

| Agent | Env | Role |
|-------|-----|------|
| Vanessa | `XAI_VANESSA_API_KEY` | Admin PA chat + Talk UI |
| Mira | `XAI_MIRA_API_KEY` | Admin companion |
| Sal | `XAI_SAL_API_KEY` / `XAI_DEBUG_SUPPORT_API_KEY` | Debug / BUILD_TASK |
| Ashley | `XAI_ASHLEY_API_KEY` / `XAI_USER_SUPPORT_API_KEY` | Customer support |
| TTS | `XAI_TTS_API_KEY` | Speech only |

**Never** use `XAI_API_KEYS` for chat or TTS.

## How it works

- Chat: support routes → `_support_agent_key(role)` → xAI Responses API
- STT: browser SpeechRecognition — start on **user gesture** (no async gap before `rec.start()`)
- TTS: `/studios/support/tts` with TTS key only — **one** speak path (no dual cloud+browser)
- Admin-only: hide Vanessa/Mira from non-admins

## Files

- `app.py` — support + TTS only
- `static/js/vanessa_voice.js`, `vanessa_popup.js`
- `templates/partials/vanessa_popup.html`, `templates/support.html`
- `sal_site_knowledge.py` if Sal context

## Integration

| Other | Contract |
|-------|----------|
| Frontend | Vanessa FAB **bottom-left**; library **bottom-right**; you don’t move library |
| Backend | Keys stay siloed; they own image pool |
| Characters/Photos | No shared generate code |
| **Site broken / user “not working”** | Run **D-box** (`/d-box` · skill `percfect-d-box`) — any support agent (incl. **Ashley later**) can trigger **three** ops agents: Render + Supabase/Vercel + Debugger. See `OPS_RENDER.md`, `OPS_SUPABASE_VERCEL.md`, `OPS_DEBUGGER.md` |

### Future: Ashley → D-box

When Ashley is wired to tools/automation, “something’s broken” should map to **run D-box** (not guess). Until then: human/agent types `/d-box` or “run the D box.”

## Parallel

- Claim `ACTIVE_AGENTS.md` lane Support
- Don’t edit `xai_keys.py`
- Deploy lock before ship

## Smoke

- Admin: Vanessa opens, mic, TTS once
- Non-admin: no Vanessa
- Ashley path still works for help
