# Pages / backend CHANGELOG (agent notes)

## 2026-07-15 — task 10: Arena/video poll HTTP 400 fail-fast

**Status:** helpers + tests landed; **app.py wire-up still required** (app.py was not in agent CURRENT FILES — do not guess full file).

**Bug:** `_poll_xai_video_job` soft-continued on poll HTTP 400 until 480s timeout  
(`video generation timed out after 480s. (poll HTTP 400)` · job `737d98f9-…`).

**Fix modules:**
- `xai_video_poll.py` — `poll_http_error_decision`, redacted body snippet, fail after 3×4xx or terminal body / 401/403/404 immediate
- `tests/test_xai_video_poll_failfast.py` — proves &lt;30s fail-fast

**Next (VP / agent with app.py):** surgical replace of `if not poll.ok: last_err=…; continue` per  
`HANDOFFS/changes/sessions/2026-07-15_task10_video_poll_failfast.md`.

**Do not:** change credits, prompts, key silos, or delete any route/page.
