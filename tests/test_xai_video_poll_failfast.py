"""Task 10: video poll HTTP 400 must fail fast (not burn 480s)."""

from __future__ import annotations

import time
import unittest
from types import SimpleNamespace

from xai_video_poll import (
    format_poll_fail_exception,
    format_poll_timeout_exception,
    is_terminal_error_body,
    poll_http_error_decision,
    redact_body,
    run_poll_loop,
)


class TestRedactAndTerminal(unittest.TestCase):
    def test_redact_bearer(self):
        s = redact_body('{"err":"nope"} Authorization: Bearer sk-abc123XYZ secret')
        self.assertIn("[REDACTED]", s)
        self.assertNotIn("sk-abc123XYZ", s)

    def test_terminal_body(self):
        self.assertTrue(is_terminal_error_body('{"error":"invalid request_id"}'))
        self.assertTrue(is_terminal_error_body("Request not found"))
        self.assertFalse(is_terminal_error_body(""))
        self.assertFalse(is_terminal_error_body("{"status":"processing"}"))


class TestPollHttpErrorDecision(unittest.TestCase):
    def test_400_first_two_soft_third_fails(self):
        err, n, fail = poll_http_error_decision(400, '{"error":"bad"}', 0)
        self.assertIn("poll HTTP 400", err)
        self.assertIn("bad", err)
        self.assertEqual(n, 1)
        # body has terminal marker "bad request"? "bad" alone is not enough
        # "error" is not in markers; "bad" alone → soft until streak
        self.assertFalse(fail)

        err, n, fail = poll_http_error_decision(400, '{"msg":"retry"}', 1)
        self.assertEqual(n, 2)
        self.assertFalse(fail)

        err, n, fail = poll_http_error_decision(400, '{"msg":"retry"}', 2)
        self.assertEqual(n, 3)
        self.assertTrue(fail)
        self.assertIn("HTTP 400", err)

    def test_400_terminal_body_fails_immediately(self):
        err, n, fail = poll_http_error_decision(
            400, '{"error":"invalid request"}', 0
        )
        self.assertTrue(fail)
        self.assertEqual(n, 1)
        self.assertIn("invalid", err.lower())

    def test_401_403_404_immediate(self):
        for code in (401, 403, 404):
            err, n, fail = poll_http_error_decision(code, "nope", 0)
            self.assertTrue(fail, msg=f"code={code}")
            self.assertIn(f"HTTP {code}", err)

    def test_5xx_soft_resets_streak(self):
        err, n, fail = poll_http_error_decision(503, "overload", 2)
        self.assertFalse(fail)
        self.assertEqual(n, 0)
        self.assertIn("HTTP 503", err)


class TestRunPollLoopFailFast(unittest.TestCase):
    def test_three_400s_fail_under_30s(self):
        calls = {"n": 0}

        def do_poll():
            calls["n"] += 1
            return SimpleNamespace(
                ok=False,
                status_code=400,
                text='{"error":"upstream rejected poll"}',
            )

        sleeps = []

        def fake_sleep(sec):
            sleeps.append(sec)

        t0 = time.monotonic()
        with self.assertRaises(Exception) as ctx:
            run_poll_loop(
                do_poll=do_poll,
                is_ok=lambda r: bool(r.ok),
                status_code_of=lambda r: r.status_code,
                body_of=lambda r: r.text,
                parse_done=lambda r: None,
                parse_failed=lambda r: None,
                max_wait_sec=480.0,
                initial_delay=2.0,
                sleep_fn=fake_sleep,
                monotonic_fn=time.monotonic,
                max_consecutive_4xx=3,
            )
        elapsed = time.monotonic() - t0

        self.assertLess(elapsed, 30.0, f"fail-fast took {elapsed:.1f}s")
        self.assertEqual(calls["n"], 3)
        msg = str(ctx.exception)
        self.assertIn("HTTP 400", msg)
        self.assertIn("poll failed", msg.lower())
        # body snippet present
        self.assertTrue(
            "rejected" in msg.lower() or "upstream" in msg.lower(),
            msg,
        )

    def test_pending_then_done_keeps_adaptive_path(self):
        seq = [
            SimpleNamespace(ok=True, status_code=200, text='{"status":"pending"}'),
            SimpleNamespace(
                ok=True,
                status_code=200,
                text='{"status":"done","video":{"url":"https://x/v.mp4"}}',
            ),
        ]
        idx = {"i": 0}

        def do_poll():
            r = seq[idx["i"]]
            idx["i"] += 1
            return r

        def parse_done(r):
            if "done" in (r.text or ""):
                return {"video": {"url": "https://x/v.mp4"}}
            return None

        out = run_poll_loop(
            do_poll=do_poll,
            is_ok=lambda r: r.ok,
            status_code_of=lambda r: r.status_code,
            body_of=lambda r: r.text,
            parse_done=parse_done,
            parse_failed=lambda r: None,
            max_wait_sec=60.0,
            initial_delay=0.01,
            max_delay=0.02,
            sleep_fn=lambda _s: None,
        )
        self.assertEqual(out["video"]["url"], "https://x/v.mp4")

    def test_timeout_message_includes_last_err(self):
        def do_poll():
            return SimpleNamespace(ok=False, status_code=503, text="busy")

        # Force immediate timeout by max_wait_sec=0 and monotonic that advances
        clock = {"t": 0.0}

        def mono():
            return clock["t"]

        def sleep(_s):
            clock["t"] += 1.0  # advance past max_wait

        with self.assertRaises(Exception) as ctx:
            run_poll_loop(
                do_poll=do_poll,
                is_ok=lambda r: r.ok,
                status_code_of=lambda r: r.status_code,
                body_of=lambda r: r.text,
                parse_done=lambda r: None,
                parse_failed=lambda r: None,
                max_wait_sec=0.5,
                initial_delay=0.01,
                sleep_fn=sleep,
                monotonic_fn=mono,
            )
        msg = str(ctx.exception)
        self.assertIn("timed out", msg.lower())
        self.assertIn("HTTP 503", msg)

    def test_format_helpers(self):
        self.assertIn(
            "poll failed",
            format_poll_fail_exception("poll HTTP 400: nope").lower(),
        )
        self.assertEqual(
            format_poll_timeout_exception(480, "poll HTTP 400"),
            "video generation timed out after 480s. (poll HTTP 400)",
        )


if __name__ == "__main__":
    unittest.main()
