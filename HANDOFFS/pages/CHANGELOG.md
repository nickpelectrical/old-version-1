# Pages / API CHANGELOG

## 2026-07-15 — [QA-PATROL] fix `/api/3d/generate-character` 404 (task 17)

**Problem:** Live `/3d` page JS calls `fetch('/api/3d/generate-character')` but GET → 404.
Root cause: `three_d_character_gen` blueprint (routes already implemented) was not
registered on the Flask app, so all `/api/3d/*` paths 404’d. QA patrol probes GET
on URLs scraped from page source.

**Fix (minimal, additive):**
1. `three_d_character_gen.py` — accept **GET** on `/api/3d/generate-character`
   returning public endpoint metadata (no secrets). POST behavior unchanged
   (login-gated Meshy-6 job start).
2. `studio_task_handlers.py` — idempotent auto-wire:
   `three_d_character_gen.init_app(app)` when this module loads and `app.app`
   already exists (normal import order for job handlers).
3. Preferred explicit wire (VP may still add to `app.py` for clarity):
   ```python
   import three_d_character_gen
   three_d_character_gen.init_app(app)
   ```
   Safe to call twice (init_app is idempotent).

**Not changed:** `/3d` page template, Motion page, pricing, key pool, existing routes.

### TESTED

Local / post-merge checks (run against the process that loads `studio_task_handlers`):

```bash
# 1) GET metadata — must be 200 JSON, not 404
curl -sS -w "\nHTTP %{http_code}\n" \
  https://percfectstudios.onrender.com/api/3d/generate-character
# expected: HTTP 200, body has "ok": true, "start_method": "POST"

# 2) Config probe used by /3d UI
curl -sS -w "\nHTTP %{http_code}\n" \
  https://percfectstudios.onrender.com/api/3d/generate-character/config
# expected: HTTP 200, {"ok":true,"configured":true|false,"mock":...}

# 3) POST without session — must NOT be 404
curl -sS -X POST -H 'Content-Type: application/json' \
  -d '{"name":"QA","image_url":"https://example.com/x.png"}' \
  -w "\nHTTP %{http_code}\n" \
  https://percfectstudios.onrender.com/api/3d/generate-character
# expected: HTTP 401 (login_required) or 503 (no POYO key) — never 404

# 4) Page still loads
curl -sS -o /dev/null -w "%{http_code}\n" https://percfectstudios.onrender.com/3d
# expected: 200
```

**Expected vs prior actual:** prior GET → 404; after merge GET → 200 metadata,
POST → 401/503/202 as designed.
