# DAY HANDOFF — BACKEND ONLY

**You own:** Flask routes contracts, studio jobs, keys, credits wallet, Supabase persistence, gen reliability.  
**You do NOT own:** Visual redesigns, homepage marketing copy, motion MediaPipe algorithms (unless job wiring).

---

## Skills

- `/percfect-backend` (if present)
- `/percfect-xai-key-silos` **required**
- `/supabase`
- `/test` after multi-handler changes

---

## How it works

1. Route receives form/JSON → validates credits → `enqueue(studio_jobs, user, kind, payload)`.
2. Worker (inline or postgres claim) runs `studio_task_handlers.dispatch(kind)`.
3. Handler calls xAI with **explicit image key** or support key by role.
4. Persist media to Supabase `previews`; insert `generations`; return job result.
5. Browser polls `/percfectstudios/generation-job/<id>`.

## Key files

- `app.py` — routes, `generate_image_xai`, `_support_agent_key`, persist helpers
- `xai_keys.py` — **IMAGE only**
- `studio_jobs.py`, `studio_enqueue.py`, `studio_task_handlers.py`
- `credit_wallet.py`
- `studio_worker.py` if separate workers

## Integration with other lanes

| Other lane | You provide | They provide |
|------------|-------------|--------------|
| Photos/Characters/Arena | Stable routes + job kinds + costs | Payload fields, UI only |
| Support | TTS/chat key resolution only | UI/voice UX |
| Frontend | JSON shapes for jobs | No charge logic |

## Parallel rules

- Claim in `ACTIVE_AGENTS.md`
- If Photos day needs a route fix → coordinate; don’t both rewrite `generate_image_xai` blindly
- **Deploy lock** before push

## Smoke

```bash
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers
# key_count > 0, handlers include image, batch, character_*, arena, …
```

## Do NOT

- Mix keys
- Redesign templates
- Five deploys in a row
