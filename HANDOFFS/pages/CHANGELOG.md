# Pages CHANGELOG

## 2026-07-14 — 3D: Generate 3D Character via PoYo Meshy-6

**task_id:** `fa146b12-8527-4a18-a6dc-b15deaacaba6`  
**branch:** `lane/3d-meshy6-generate-char`

### What shipped
- `poyo_client.py`: `create_meshy_task()`, `_output_glb_url()`, `generate_meshy_character()` on model `meshy-6-image-to-3d`. Reuses existing async create/poll paths.
- `three_d_character_gen.py` (new Blueprint):
  - `GET  /api/3d/generate-character/config`
  - `POST /api/3d/generate-character` (login-gated; image upload or library URL; rig default on)
  - `GET  /api/3d/generate-character/<job_id>` (poll; on success stores GLB)
  - `GET  /api/3d/characters` (roster)
  - `POST /api/3d/upload-character` (same roster store helper)
  - Roster path: `static/user_glb_characters/<user>/…` + `data/user_glb_characters.json`
  - Graceful 503 + clear message when `POYO_API_KEY` missing (page still loads)
  - `POYO_MESHY_MOCK=1` exercises full pipeline without billing
- `templates/percfect_3d.html`: additive **Generate 3D Character** panel + roster; stage switcher preserves selected GLB. No routes/pages removed.

### Wire-up required in `app.py` (2 lines — do not bulldoze existing routes)
```python
import three_d_character_gen
three_d_character_gen.init_app(app)
```
Place near other blueprint / late route registrations. Deploy-sensitive: needs `POYO_API_KEY` on Render for live Meshy calls (Nick adding). Optional: `PUBLIC_BASE_URL` / `RENDER_EXTERNAL_URL` so uploaded source photos are fetchable by PoYo. Optional test: `POYO_MESHY_MOCK=1`.

### TESTED
Environment: local module import + mock pipeline shape (no Render key assumed).

1. **Import / API surface**
   ```bash
   python -c "import poyo_client; assert hasattr(poyo_client,'create_meshy_task'); assert poyo_client.POYO_MODEL_MESHY_6=='meshy-6-image-to-3d'; print('poyo_client ok', poyo_client.is_configured())"
   python -c "import three_d_character_gen; print('blueprint', three_d_character_gen.bp.name)"
   ```
   Expected: prints ok / blueprint name without raising.

2. **Config endpoint shape (after init_app)**
   ```bash
   curl -sS https://percfectstudios.onrender.com/api/3d/generate-character/config | head -c 400
   ```
   Expected JSON: `{ok, configured, mock, model, message?}`.
   - If key absent: `configured: false` and a clear `message` (not a hard page crash).
   - `/3d` HTML still 200.

3. **Mock end-to-end pipeline** (local Flask with `POYO_MESHY_MOCK=1` + logged-in session cookie):
   ```bash
   # start job (multipart or JSON)
   curl -sS -c /tmp/ps.ck -b /tmp/ps.ck -X POST http://127.0.0.1:5000/api/3d/generate-character \
     -H 'Content-Type: application/json' \
     -d '{"name":"Mock Hero","image_url":"https://example.com/x.png","rig":true}'
   # → 202 {job_id, status:processing, mock:true}

   # poll twice
   curl -sS -b /tmp/ps.ck http://127.0.0.1:5000/api/3d/generate-character/<job_id>
   # → processing then done + character.glb_url under /static/user_glb_characters/…

   curl -sS -b /tmp/ps.ck http://127.0.0.1:5000/api/3d/characters
   # → characters[] includes the new entry
   ```
   Expected: job reaches `done`, roster lists character, `/3d` UI can set iframe `?glb=` to that URL on street or Colosseum stage.

4. **No-key degradation**
   ```bash
   env -u POYO_API_KEY POYO_MESHY_MOCK=0 curl -sS -o /tmp/out -w '%{http_code}' \
     -X POST http://127.0.0.1:5000/api/3d/generate-character \
     -H 'Content-Type: application/json' -d '{"image_url":"https://example.com/x.png"}'
   ```
   Expected: `503` body mentions `POYO_API_KEY` / unavailable; `/3d` stage iframe still works.

5. **UI smoke**
   - Open `/3d` — stage board + Colosseum buttons still work.
   - Generate panel visible; config line shows ready / warn / missing-key.
   - After mock done, roster click loads GLB on selected stage.

VP re-verify after merge: curl config + status codes on live Render; screenshot Generate panel; only mark DONE when live key path confirmed or mock evidence accepted.
