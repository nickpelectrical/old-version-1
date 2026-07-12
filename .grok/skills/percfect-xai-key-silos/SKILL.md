---
name: percfect-xai-key-silos
description: >
  Enforce PercfectAI xAI API key silos: IMAGE keys never touch chat or voice;
  person-named chat keys (Vanessa/Mira/Sal/Ashley) never do image or TTS;
  TTS is XAI_TTS_API_KEY only. Use when Nick says mix keys, wrong key, voice key
  for images, chat on image pool, API keys, XAI_API_KEYS, XAI_VANESSA, XAI_TTS,
  rate limits, key rotation, or runs /percfect-xai-key-silos. Load before any
  change to xai_keys.py, _support_agent_key, or generation/TTS auth.
---

# Percfect xAI key silos (NEVER MIX)

Nick’s hard rule: **three silos**. Mixing keys is how gens and voice break.

## The map (memorize)

| Silo | Env on Render | Who uses it | Code |
|------|----------------|-------------|------|
| **IMAGE / VIDEO** | `XAI_API_KEYS` (comma pool) | Photos, video, batch, Imagine | `xai_keys.py` → `load_xai_keys` / `next_key` |
| **CHAT · Vanessa** | `XAI_VANESSA_API_KEY` | Vanessa text only | `app._support_agent_key("vanessa")` |
| **CHAT · Mira** | `XAI_MIRA_API_KEY` | Mira text only | `_support_agent_key("mira")` |
| **CHAT · Sal** | `XAI_SAL_API_KEY` or `XAI_DEBUG_SUPPORT_API_KEY` | Sal / debug agent | `_support_agent_key("sal"/"debug")` |
| **CHAT · Ashley** | `XAI_ASHLEY_API_KEY` or `XAI_USER_SUPPORT_API_KEY` | User support | `_support_agent_key("ashley"/"user")` |
| **VOICE / TTS** | `XAI_TTS_API_KEY` | Ara/Eve speech only | `_support_agent_key("tts")` → `/studios/support/tts` |

Optional media aliases still image-only (see `xai_keys.py`): `XAI_IMAGE_API_KEYS`, `XAI_IMAGE_VIDEO_KEY`, `XAI_GENERATE_API_KEY`.

## Hard rules

1. **Never** put Vanessa/Mira/Sal/Ashley/TTS keys into `XAI_API_KEYS`.
2. **Never** call image/video APIs with a chat or TTS key.
3. **Never** call chat or TTS with an image-pool key.
4. **No cross-person fallthrough** (Vanessa does not borrow Mira).
5. Image jobs: pass **explicit** `api_key=next_key()` in handlers (ContextVar alone is unsafe in thread pools).
6. Do **not** “fix slow gen” by shuffling speech onto the image pool (that was reverted for a reason).

## Forbidden in image pool

`xai_keys.py` maintains `_FORBIDDEN_IN_IMAGE_POOL` (person + support + TTS env names). Do not re-add:

- `XAI_VANESSA_API_KEY`, `XAI_MIRA_API_KEY`, `XAI_TTS_API_KEY`
- Support/debug aliases, `XAI_ALL_MODELS_KEY` as auto-fallback into the image pool when it re-mixes chat

## Where to change keys

| Task | File | Do |
|------|------|-----|
| Image/video auth | `xai_keys.py` | Only media envs; round-robin `next_key` |
| Chat / TTS auth | `app.py` → `_support_agent_key` | One role → one env |
| Photo/batch jobs | `studio_task_handlers.py` | `api_key=next_key()` on each gen |
| TTS route | `app.py` support TTS | `_support_agent_key("tts")` only |

## Live sanity check

```bash
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers
# expect key_count > 0 (e.g. 15) — those are IMAGE keys only
```

If image gen fails after key work: check Render **`XAI_API_KEYS`** is the **media** pool, not a voice key.

## Do not

- Paste full API keys into chat, logbook, or commits
- “Unify” all keys into one env for convenience
- Use `XAI_API_KEY` (singular) or ALL_MODELS as a silent chat+image dual-use without Nick’s explicit order

## After any key change

1. Log in `AI_LOGBOOK.md` (newest top).
2. Deploy Studio: `git push origin main` (Render) only when Nick approved.
3. Smoke: `task-handlers` key_count + one real generate if possible.

## Related

- Full handoff: `~/percfectstudios/SESSION_HANDOFF_2026-07-12.md`
- Permanent MAP: top of `AI_LOGBOOK.md`
- Photos path: skill `percfect-studio-photos`
- Vanessa/TTS: skill `percfect-vanessa-support`
