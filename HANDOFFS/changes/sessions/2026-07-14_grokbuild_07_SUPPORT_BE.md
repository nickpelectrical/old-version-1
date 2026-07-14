# Session — 2026-07-14 · grok-build · 07_SUPPORT_BE

**task_id:** `74cda14d-f492-4b74-9a82-4204d4ecd427`  
**topic:** Ashley support-chat mojibake (em-dash → `Ã¢â‚¬â€`)

## What shipped

1. **`support_encoding.py`** (new)
   - `ensure_utf8_text()` — latin-1→utf-8 mojibake repair (up to 2 passes)
   - `decode_http_body_utf8()` — strict UTF-8 body decode for xAI/HTTP JSON

2. **`support_escalations.py`**
   - Run `ensure_utf8_text` on all text fields at write time
   - Clean rows on list/read (legacy inbox rows)
   - `json.dumps(..., ensure_ascii=False)` so stored JSON keeps real Unicode

3. **`templates/support.html`**
   - `fixMojibake()` on bot replies (Ashley + Sal) and escalation text before `textContent` / history
   - Prevents re-sending mangled assistant turns in `history`

## Root cause (app.py — not patched this PR)

`app.py` was **not in the agent file bundle**, so the source parse site was not edited here (standing order: no guessing full-file rewrites).

Almost certainly in the support chat xAI call:

```python
# BAD — requests may decode body as ISO-8859-1 / wrong apparent encoding
data = resp.json()          # uses resp.text under the hood
# or: data = json.loads(resp.text)

# GOOD
import json
from support_encoding import ensure_utf8_text, decode_http_body_utf8

data = json.loads(decode_http_body_utf8(resp.content))
# ... extract reply string from Responses API payload ...
reply = ensure_utf8_text(reply)
return jsonify({"reply": reply, ...})
```

Also force on any other support agents that share the same helper (Sal / Vanessa / Mira) when touching that block.

## How to verify

1. Open `/studios/support` (logged in).
2. Ask Ashley something that elicits an em-dash or curly quote (e.g. billing / Version 2 copy).
3. Confirm reply shows `—` / `'` / `"`, **not** `Ã¢â‚¬â€` / `â€"`.
4. Admin: escalate a fake bug → Sal inbox + Sal panel text also clean.
5. After app.py UTF-8 parse lands: network tab JSON for `/studios/support/chat` should already contain real Unicode (no repair needed).

## Out of scope

- No route deletes/replacements
- Vanessa popup JS left alone (task: Ashley / support chat only)
- No key / prompt / deploy changes
