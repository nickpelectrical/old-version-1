"""Fail-fast helpers for xAI video job polling.

Task 10 / DEBUG: `_poll_xai_video_job` treated HTTP 400 as a soft error and
burned the full max_wait_sec (480s). These helpers classify poll HTTP errors so
callers can fail fast on 4xx while keeping adaptive delays for true pending
states and transient 5xx.

Usage inside `app.py` `_poll_xai_video_job` (minimal):

    from xai_video_poll import poll_http_error_decision, format_poll_fail_exception

    consecutive_4xx = 0
    ...
    if not poll.ok:
        last_err, consecutive_4xx, fail_now = poll_http_error_decision(
            poll.status_code, getattr(poll, "text", None), consecutive_4xx
        )
        if fail_now:
            raise Exception(format_poll_fail_exception(last_err))
        time.sleep(min(2.0, delay if 'delay' in dir() else 2.0))
        continue
    consecutive_4xx = 0
"""

from __future__ import annotations

import re
import time
from typing import Any, Callable, Optional, Tuple

# Immediate fail on these; other 4xx fail after MAX_CONSECUTIVE_4XX
IMMEDIATE_4XX = frozenset({401, 403, 404})
MAX_CONSECUTIVE_4XX = 3
BODY_SNIP_LEN = 240

_REDACT = re.compile(
    r"(Bearer\s+)[A-Za-z0-9._\-]+|"
    r"(api[_-]?key[\"']?\s*[:=]\s*[\"']?)[A-Za-z0-9._\-]+|"
    r"(sk-[A-Za-z0-9]+)|"
    r"(xai-[A-Za-z0-9]+)",
    re.I,
)

_TERMINAL_BODY_MARKERS = (
    "invalid",
    "not found",
    "unauthorized",
    "forbidden",
    "expired",
    "does not exist",
    "bad request",
    "unknown request",
    "no such",
    "permission",
    "authentication",
    "malformed",
    "not exist",
    "already failed",
    "cancelled",
    "canceled",
    "rejected",
    "not_found",
    "invalid_request",
)


def redact_body(text: Optional[str], limit: int = BODY_SNIP_LEN) -> str:
    """Collapse whitespace and strip obvious secrets from a poll body snippet."""
    if not text:
        return ""
    s = _REDACT.sub(r"\1[REDACTED]", str(text))
    s = " ".join(s.split())
    if len(s) > limit:
        return s[: limit - 3] + "..."
    return s


def is_terminal_error_body(body: Optional[str]) -> bool:
    b = (body or "").lower()
    if not b:
        return False
    return any(m in b for m in _TERMINAL_BODY_MARKERS)


def poll_http_error_decision(
    status_code: int,
    body_text: Optional[str],
    consecutive_4xx: int,
    *,
    max_consecutive_4xx: int = MAX_CONSECUTIVE_4XX,
) -> Tuple[str, int, bool]:
    """Classify a non-OK video poll response.

    Returns:
        last_err: log / exception fragment (includes redacted body snippet)
        new_consecutive_4xx: updated 4xx streak counter
        fail_now: True → raise immediately (do not keep polling to max_wait)
    """
    try:
        code = int(status_code)
    except (TypeError, ValueError):
        code = 0

    snip = redact_body(body_text)
    last_err = f"poll HTTP {code}"
    if snip:
        last_err = f"{last_err}: {snip}"

    # Client errors — fail fast (do not burn 480s)
    if 400 <= code < 500:
        n = int(consecutive_4xx or 0) + 1
        if (
            code in IMMEDIATE_4XX
            or n >= max_consecutive_4xx
            or is_terminal_error_body(body_text)
        ):
            return last_err, n, True
        return last_err, n, False

    # 5xx / other — soft (transient); reset 4xx streak
    return last_err, 0, False


def format_poll_fail_exception(last_err: str) -> str:
    """Exception message for fail-fast poll errors (not the timeout path)."""
    return f"video generation poll failed ({last_err})"


def format_poll_timeout_exception(max_wait_sec: int, last_err: Optional[str]) -> str:
    """Exception message matching existing timeout wording."""
    if last_err:
        return f"video generation timed out after {max_wait_sec}s. ({last_err})"
    return f"video generation timed out after {max_wait_sec}s."


def run_poll_loop(
    *,
    do_poll: Callable[[], Any],
    is_ok: Callable[[Any], bool],
    status_code_of: Callable[[Any], int],
    body_of: Callable[[Any], Optional[str]],
    parse_done: Callable[[Any], Optional[dict]],
    parse_failed: Callable[[Any], Optional[str]],
    max_wait_sec: float = 480.0,
    initial_delay: float = 2.0,
    max_delay: float = 10.0,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
    max_consecutive_4xx: int = MAX_CONSECUTIVE_4XX,
) -> dict:
    """Generic video poll loop with 4xx fail-fast (for unit tests + optional use).

    `do_poll` should perform one HTTP poll and return a response-like object.
    `parse_done` returns the final job dict when complete, else None.
    `parse_failed` returns an error string when the job is terminal-failed, else None.
    """
    start = monotonic_fn()
    last_err: Optional[str] = None
    consecutive_4xx = 0
    delay = float(initial_delay)

    while (monotonic_fn() - start) < float(max_wait_sec):
        poll = do_poll()
        if not is_ok(poll):
            last_err, consecutive_4xx, fail_now = poll_http_error_decision(
                status_code_of(poll),
                body_of(poll),
                consecutive_4xx,
                max_consecutive_4xx=max_consecutive_4xx,
            )
            if fail_now:
                raise Exception(format_poll_fail_exception(last_err))
            sleep_fn(min(2.0, delay))
            continue

        consecutive_4xx = 0
        failed_msg = parse_failed(poll)
        if failed_msg:
            raise Exception(failed_msg)

        done = parse_done(poll)
        if done is not None:
            return done

        # pending / processing — adaptive delay
        sleep_fn(delay)
        delay = min(delay * 1.5, float(max_delay))

    raise Exception(format_poll_timeout_exception(int(max_wait_sec), last_err))
