# Pages / agent CHANGELOG

Notes left when a change is partial, blocked, or needs VP follow-up.

---

## 2026-07-14 — Ashley support-chat mojibake (partial source fix)

**task_id:** `74cda14d-f492-4b74-9a82-4204d4ecd427`

**Shipped:** display + escalation persistence repair (`support_encoding.py`, `support_escalations.py`, `templates/support.html`).

**Still needed in `app.py` (support chat xAI path):** parse response body as UTF-8 and run `ensure_utf8_text` on the reply before `jsonify`:

```python
data = json.loads(resp.content.decode("utf-8"))
reply = ensure_utf8_text(reply)
```

`app.py` was not in the build-task file bundle; do not invent a full-file rewrite. Wire the two lines at the existing `/studios/support/chat` xAI response parse site, then re-test Ashley em-dashes.
