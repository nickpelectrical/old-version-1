"""Per-stage generation timing — P0 PERF instrumentation.

Log line prefix: GEN_TIMING
Stages (ms from enqueue/job start): enqueued → claimed → xai_start →
xai_first_poll → xai_done → persist_start → persist_done → done

Also records: queue_depth, busy_slots, max_slots, key_tail (last 6),
model, poll_interval_ms, kind, job_id, user_id.
"""

from __future__ import annotations

import logging
import time
from contextvars import ContextVar
from typing import Any, Dict, Optional

log = logging.getLogger("gen_timing")

_current: ContextVar[Optional["GenTimer"]] = ContextVar("gen_timer", default=None)


def key_tail(api_key: Optional[str]) -> str:
    """Last 6 chars of a key for logs (never full secret)."""
    if not api_key or not isinstance(api_key, str):
        return "?"
    k = api_key.strip()
    if len(k) < 6:
        return "***"
    return k[-6:]


def current_timer() -> Optional["GenTimer"]:
    return _current.get()


def bind_timer(timer: Optional["GenTimer"]):
    """Bind timer to this context (job thread). Returns token for reset."""
    return _current.set(timer)


def reset_timer(token) -> None:
    try:
        _current.reset(token)
    except Exception:
        try:
            _current.set(None)
        except Exception:
            pass


def mark(stage: str, **meta: Any) -> None:
    t = _current.get()
    if t is not None:
        t.mark(stage, **meta)


def set_meta(**meta: Any) -> None:
    t = _current.get()
    if t is not None:
        t.set(**meta)


def log_event(event: str, **fields: Any) -> None:
    """One-shot structured log (enqueue path, no timer yet)."""
    parts = [f"GEN_TIMING event={event}"]
    for k, v in fields.items():
        if v is None:
            continue
        parts.append(f"{k}={v}")
    log.info(" ".join(parts))


class GenTimer:
    """Accumulate per-stage timestamps for one generation job."""

    def __init__(
        self,
        kind: str,
        job_id: str = "",
        user_id: int = 0,
        *,
        enqueued_mono: Optional[float] = None,
    ):
        self.kind = kind or "?"
        self.job_id = job_id or ""
        self.user_id = int(user_id or 0)
        now = time.perf_counter()
        # If caller has wall-clock enqueue mono, anchor t0 there so queue_wait is real
        if enqueued_mono is not None:
            try:
                self.t0 = float(enqueued_mono)
            except (TypeError, ValueError):
                self.t0 = now
        else:
            self.t0 = now
        self.stages_ms: Dict[str, float] = {}
        self._marks: Dict[str, float] = {"t0": self.t0}
        self.meta: Dict[str, Any] = {}
        if enqueued_mono is not None:
            self.mark("enqueued")

    def mark(self, stage: str, **meta: Any) -> None:
        now = time.perf_counter()
        self.stages_ms[stage] = round((now - self.t0) * 1000.0, 1)
        self._marks[stage] = now
        if meta:
            self.meta.update({k: v for k, v in meta.items() if v is not None})

    def set(self, **meta: Any) -> None:
        self.meta.update({k: v for k, v in meta.items() if v is not None})

    def delta_ms(self, start_stage: str, end_stage: str) -> Optional[float]:
        a = self._marks.get(start_stage)
        b = self._marks.get(end_stage)
        if a is None or b is None:
            return None
        return round((b - a) * 1000.0, 1)

    def deltas(self) -> Dict[str, Optional[float]]:
        """Named spans for the PR / log breakdown."""
        pairs = [
            ("queue_wait_ms", "enqueued", "claimed"),
            ("claim_to_xai_ms", "claimed", "xai_start"),
            ("xai_ms", "xai_start", "xai_done"),
            ("xai_submit_to_first_poll_ms", "xai_start", "xai_first_poll"),
            ("xai_poll_ms", "xai_first_poll", "xai_done"),
            ("persist_ms", "persist_start", "persist_done"),
            ("total_ms", "enqueued", "done"),
        ]
        out: Dict[str, Optional[float]] = {}
        for name, a, b in pairs:
            d = self.delta_ms(a, b)
            if d is None and name == "total_ms":
                # fallback: t0 → done
                d = self.delta_ms("t0", "done") or self.stages_ms.get("done")
            out[name] = d
        return out

    def as_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "kind": self.kind,
            "job_id": self.job_id,
            "user_id": self.user_id,
            "stages_ms": dict(self.stages_ms),
            "deltas_ms": self.deltas(),
        }
        d.update(self.meta)
        return d

    def finish(self, status: str = "done") -> Dict[str, Any]:
        if "done" not in self.stages_ms:
            self.mark("done", status=status)
        else:
            self.meta["status"] = status
        payload = self.as_dict()
        # Compact single-line log for Render grep
        stages = ",".join(f"{k}={v}" for k, v in sorted(self.stages_ms.items()))
        deltas = payload.get("deltas_ms") or {}
        dparts = ",".join(
            f"{k}={v}" for k, v in deltas.items() if v is not None
        )
        meta_keys = (
            "queue_depth", "busy_slots", "max_slots", "fast_lane_slots",
            "slot", "key_tail", "model", "poll_interval_ms", "heavy",
        )
        mparts = []
        for k in meta_keys:
            if k in self.meta:
                mparts.append(f"{k}={self.meta[k]}")
        for k, v in self.meta.items():
            if k not in meta_keys and k != "status" and not str(k).startswith("_"):
                mparts.append(f"{k}={v}")
        log.info(
            "GEN_TIMING kind=%s job=%s user=%s status=%s %s deltas[%s] stages[%s]",
            self.kind,
            (self.job_id or "")[:8],
            self.user_id,
            status,
            " ".join(mparts),
            dparts,
            stages,
        )
        return payload
