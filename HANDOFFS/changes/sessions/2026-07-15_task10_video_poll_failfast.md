# Session — task 10 video poll HTTP 400 fail-fast

**Date:** 2026-07-15  
**Agent:** Grok Build (task_id `10`)  
**Branch:** `video-poll-400-failfast`  
**Severity:** P1

## Problem

`_poll_xai_video_job` in `app.py` treated non-OK poll responses (including **HTTP 400**) as soft errors: set `last_err` and **continued until max_wait_sec (480s)**.

Live Render:

```
Exception: video generation timed out after 480s. (poll HTTP 400)
studio job 737d98f9-a98c-4397-88a6-4e6c831227bd failed
```

Stack: `handle_arena` → `generate_video_xai` → `_poll_xai_video_job`

## What shipped in this PR

| File | Role |
|------|------|
| `xai_video_poll.py` | Pure helpers: redact body, 4xx decision, generic poll loop |
| `tests/test_xai_video_poll_failfast.py` | Unit tests: 3×400 &lt;30s, body in message, 401/404 immediate |

**No** credit pricing / prompts / key silo changes.

## REQUIRED app.py surgical edit (not applied — app.py not in agent CURRENT FILES)

Locate `_poll_xai_video_job` (~line 2714). Before the poll loop, init:

```python
consecutive_4xx = 0
```

Replace the soft-fail block:

```python
if not poll.ok:
    last_err = f"poll HTTP {poll.status_code}"
    continue
```

with:

```python
if not poll.ok:
    from xai_video_poll import (
        poll_http_error_decision,
        format_poll_fail_exception,
    )
    last_err, consecutive_4xx, fail_now = poll_http_error_decision(
        poll.status_code,
        getattr(poll, "text", None),
        consecutive_4xx,
    )
    if fail_now:
        raise Exception(format_poll_fail_exception(last_err))
    # soft (e.g. first 1–2 non-terminal 4xx, or 5xx): brief backoff
    time.sleep(min(2.0, delay if delay else 2.0))
    continue
# on successful HTTP response, reset streak:
consecutive_4xx = 0
```

Keep existing adaptive delays for pending/processing. Do **not** change timeout message format for true timeouts (`video generation timed out after {n}s. ({last_err})`).

Optional: hoist the import to module top of `app.py`.

## TESTED

```bash
# Unit / logic (no credits, no network)
python3 -m pytest tests/test_xai_video_poll_failfast.py -q
# or:
python3 -m unittest tests.test_xai_video_poll_failfast -v
```

Expected:
- `test_three_400s_fail_under_30s` PASS — exception in &lt;30s, message contains `HTTP 400` + body snippet
- `test_401_403_404_immediate` PASS
- `test_pending_then_done_keeps_adaptive_path` PASS
- `test_5xx_soft_resets_streak` PASS

After app.py wire-up (VP or follow-up):
- Arena video gen that hits bad poll should fail fast; job poll endpoint still 200 with `status=failed` and error text including HTTP 400 + snippet.
- Zero credit burn required for code review of helpers.

## Verify (live, after app.py merge)

```bash
python3 .grok/skills/percfect-error-log-master/scripts/pull_render_logs.py \
  --hours 3 --grep "poll HTTP|poll failed|video generation timed out|studio job .* failed"
```

Bad poll should show `video generation poll failed (poll HTTP 400: …)` within seconds, not 480s timeout.

## Out of scope

- Credit pricing, prompts, key silos
- Arena UI / routes (no page deleted or replaced)
