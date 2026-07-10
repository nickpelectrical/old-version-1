"""Enqueue studio generation tasks — one entry point for all routes."""

from __future__ import annotations

from typing import Any, Dict


def enqueue(runner, user_id: int, kind: str, payload: Dict[str, Any]) -> str:
    from studio_task_handlers import dispatch

    job_id = runner.create(user_id, kind, payload)
    runner.start(job_id, lambda: dispatch(kind, user_id, payload))
    return job_id


def async_payload(job_id: str) -> Dict[str, Any]:
    return {"job_id": job_id, "status": "pending", "async": True}