"""Enqueue studio generation tasks — one entry point for all routes."""

from __future__ import annotations

import time
from typing import Any, Dict


def enqueue(runner, user_id: int, kind: str, payload: Dict[str, Any]) -> str:
    from studio_task_handlers import dispatch

    # Stamp enqueue time for GEN_TIMING queue_wait measurement (P0 PERF).
    payload = dict(payload or {})
    payload["_enqueued_mono"] = time.perf_counter()
    payload["_enqueued_wall"] = time.time()
    payload["_enqueue_kind"] = kind

    t0 = time.perf_counter()
    job_id = runner.create(user_id, kind, payload)
    create_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    try:
        from gen_timing import log_event

        stats = {}
        try:
            stats = runner._stats() if hasattr(runner, "_stats") else {}
        except Exception:
            stats = {}
        log_event(
            "enqueued",
            kind=kind,
            job_id=(job_id or "")[:8],
            user_id=user_id,
            create_ms=create_ms,
            queue_depth=stats.get("waiting"),
            busy_slots=stats.get("active"),
            max_slots=stats.get("max_concurrent") or getattr(runner, "max_slots", None),
            fast_lane_slots=stats.get("fast_lane_slots") or getattr(runner, "fast_lane_slots", None),
            heavy=0 if kind in getattr(
                __import__("studio_jobs", fromlist=["FAST_LANE_KINDS"]),
                "FAST_LANE_KINDS",
                set(),
            ) else 1,
        )
    except Exception:
        pass

    runner.start(job_id, lambda: dispatch(kind, user_id, payload))
    return job_id


def async_payload(job_id: str) -> Dict[str, Any]:
    return {"job_id": job_id, "status": "pending", "async": True}
