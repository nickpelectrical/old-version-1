---
name: percfect-backend
description: >
  Percfect Studio backend: Flask routes, studio async jobs, credit wallet, Supabase
  persist, xAI image calls with siloed keys. Use when Nick says backend, jobs,
  enqueue, generation-job, credits charge, API route, worker, or runs /percfect-backend.
  Pair with percfect-xai-key-silos. Not UI redesign.
---

# Percfect Backend

## Stack

- Flask `app.py`
- `studio_enqueue` → `studio_jobs` → `studio_task_handlers`
- Supabase users / generations / storage / optional generation_jobs
- Image auth: `xai_keys.py` only
- Chat/TTS auth: `_support_agent_key` only

## Rules

1. Explicit `api_key=next_key()` for image work in threads.
2. Never mix key silos.
3. Fail gen without charging when no URL returned.
4. Logbook + deploy lock when shipping (see `HANDOFFS/00_COORDINATION.md`).

## Handoff

`HANDOFFS/06_BACKEND.md`
