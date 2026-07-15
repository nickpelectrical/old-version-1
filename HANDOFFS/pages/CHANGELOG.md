# Pages CHANGELOG

## 2026-07-15 — 3D Generate Character: multi-image Meshy-6 (task 1a41f3d5)

**Amends** fa146b12 (Generate 3D Character via PoYo).

### What changed
- Model switched to **`meshy-6-multi-image-to-3d`** (not single-image).
- Accepts **1–4** reference images: Front (required), Back / Left / Right (optional).
- UI on `/3d`: four labeled slots (upload or library/public URL each).
- Options: Enable Rigging (default ON) + optional Rigging Height Meters.
- `POYO_API_KEY` is live on Render — real API path; mock only if `POYO_MESHY_MOCK=1`.
- Result still stored via `store_user_glb_character` → `/api/3d/characters` roster.

### Files
- `poyo_client.py` — multi-image create payload + `rigging_height_meters`
- `three_d_character_gen.py` — multi-slot parse/rehost + job metadata
- `templates/percfect_3d.html` — four-slot UI + progress

### TESTED
- Model constant = `meshy-6-multi-image-to-3d`
- Config JSON exposes `model`, `views`, `front_required`
- Missing front → 400; mock path still completes without credits
- **Live:** one manual generation max on Render after merge (do not auto-retry / burn credits)
- Verify: `curl -sS …/api/3d/generate-character/config | jq .model`

### Deploy notes
- No new secrets. `POYO_API_KEY` already on Render (2026-07-15).
- Optional: `PUBLIC_BASE_URL` / `RENDER_EXTERNAL_URL` so rehosted uploads are fetchable by PoYo.
