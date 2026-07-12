---
name: percfect-studio-photos
description: >
  Percfect Photos studio: real product UI, async generate/batch, reference slots
  (📸1️⃣ → IMAGE_N), multi-key parallel batch, credit costs, and xAI Imagine path.
  Use when Nick says photos, generate image, batch of 10, reference pics, IMAGE_N,
  ref emojis, generate-image, studio jobs, picture credits, or runs
  /percfect-studio-photos. Not princess/Perchance paywall (other skills).
---

# Percfect Studio Photos (real product path)

## Product path (do not use the mock)

| Item | Truth |
|------|--------|
| URL | `/percfectstudios/photos` (aliases: `/studio/photos`, `/studios/percfectphotos`; optional `/studios/photos`) |
| Template | **`templates/percfectstudios.html`** with `studio_mode="photos"` |
| Not product | `photos_live.html` / `/percfectstudios/photos-mock` (design only) |

## End-to-end flow

1. Browser builds `FormData` (prompt, style, `aspect_ratio`, `image_file_N` / URLs).
2. `POST /percfectstudios/generate-image` or `/percfectstudios/generate-batch` (login required).
3. Server: normalize prompt tags, rehost refs, enqueue async job.
4. Client polls `/percfectstudios/generation-job/<job_id>` via `static/js/studio_jobs.js` (`PercfectStudioJobs`).
5. Handler `image` / `batch` in `studio_task_handlers.py` → `generate_image_xai` → `_persist_image` → Supabase public URL.

## Critical files

| File | Role |
|------|------|
| `templates/percfectstudios.html` | UI: refs, size chips, generate/batch, credits |
| `static/js/studio_jobs.js` | Async poll, flatten `result`, deadlines |
| `app.py` | Routes, `generate_image_xai`, `_normalize_image_ref_tags`, `_rehost_refs_for_job` |
| `studio_task_handlers.py` | `handle_image`, `handle_batch` |
| `studio_jobs.py` / `studio_enqueue.py` | Queue + workers |
| `xai_keys.py` | **Image keys only** — see `percfect-xai-key-silos` |
| `credit_wallet.py` | Photo cost (base + refs) |

## Reference photos UX

- Up to **3** refs (Characters-style 📸 slots).
- **Empty slot** → file picker.
- **Filled slot click** → insert two emojis at cursor: `📸` + `1️⃣`/`2️⃣`/`3️⃣`.
- Backend maps to engine tags: `📸1️⃣` → `<IMAGE_1>` (also reverse order, `📸1`, etc.) via `_normalize_image_ref_tags`.
- Before enqueue: **`_rehost_refs_for_job`** turns `data:` URIs into public HTTPS URLs (avoids huge job JSON flakes).

## Keys (image only)

- Pool: `XAI_API_KEYS` via `next_key()`.
- Single + batch: pass **explicit** `api_key=next_key()` (do not rely only on ContextVar in threads).
- Batch: parallel workers ≈ min(batch_n, key_count, 10).
- **Never** use Vanessa/TTS/chat keys here.

## Credits

- Real `picture_credits` (no fake 240).
- Text-only ≈ 1 credit; refs add cost (`photo_generate_cost`).
- Batch of 10 needs 10 credits (non-admin).
- Failures must not charge when no image returned.

## Aspect ratio

- Default **1:1**. Chips: 9:16, 3:4, 16:9, 4:3 → form `aspect_ratio` → xAI payload.

## Live smoke

```bash
# key pool alive
curl -sS https://percfectstudios.onrender.com/percfectstudios/task-handlers
# expect handlers include image, batch; key_count > 0

# full E2E needs login session:
# POST /auth/login → POST /percfectstudios/generate-image → poll generation-job
# Optional: scripts/test_all_handlers_live.py
```

## When gen “doesn’t work”

1. Confirm product URL (not photos-mock).
2. `task-handlers` key_count (image pool on Render).
3. Job `status=failed` error string (filter vs key vs persist).
4. Session/login (401 on generate).
5. Credits for non-admin.
6. **Do not** “fix” by mixing voice keys into image pool.

## Related skills

- `percfect-xai-key-silos` — auth boundaries
- `percfect-image-rehost` — preview/blur/paywall pipeline (different product path)
- `imagine` — general image_gen tool craft
- `test` — full site smoke
