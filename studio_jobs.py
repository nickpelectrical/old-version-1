"""Non-blocking studio generation jobs.

Up to STUDIO_MAX_CONCURRENT_JOBS (default 5) xAI jobs run in parallel.
Additional jobs wait in a fair queue without blocking HTTP workers.
Job state lives in Supabase storage (works across gunicorn threads).
"""

from __future__ import annotations

import datetime
import json
import threading
import uuid
from typing import Any, Callable, Dict, Optional

from xai_keys import key_for_slot, max_concurrent_jobs, reset_key, use_key

PREFIX = "studio-gen"
MAX_CONCURRENT = max_concurrent_jobs()

_slot_sem = threading.BoundedSemaphore(MAX_CONCURRENT)
_active = 0
_waiting = 0
_stats_lock = threading.Lock()


def _stats() -> Dict[str, int]:
    with _stats_lock:
        return {"active": _active, "waiting": _waiting, "max_concurrent": MAX_CONCURRENT}


class StudioJobRunner:
    def __init__(self, supabase, flask_app):
        self.supabase = supabase
        self.app = flask_app

    def _path(self, job_id: str, suffix: Optional[str] = None) -> str:
        if suffix:
            return f"{PREFIX}/{job_id}.{suffix}.json"
        return f"{PREFIX}/{job_id}.json"

    def _upload(self, path: str, data: dict) -> None:
        self.supabase.storage.from_("originals").upload(
            path,
            json.dumps(data).encode("utf-8"),
            file_options={"content-type": "application/json"},
        )

    def _download_json(self, path: str) -> Optional[dict]:
        try:
            raw = self.supabase.storage.from_("originals").download(path)
            if isinstance(raw, memoryview):
                raw = raw.tobytes()
            if isinstance(raw, (bytes, bytearray)):
                text = raw.decode("utf-8")
            else:
                text = str(raw)
            return json.loads(text)
        except Exception:
            return None

    def create(self, user_id: int, kind: str, payload: dict) -> str:
        job_id = str(uuid.uuid4())
        job = {
            "id": job_id,
            "user_id": user_id,
            "kind": kind,
            "payload": payload,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }
        self._upload(self._path(job_id), job)
        return job_id

    def load(self, job_id: str) -> Optional[dict]:
        return self._download_json(self._path(job_id))

    def mark(self, job_id: str, suffix: str, data: dict) -> None:
        self._upload(self._path(job_id, suffix), data)

    def marker_exists(self, job_id: str, suffix: str) -> bool:
        return self._download_json(self._path(job_id, suffix)) is not None

    def status(self, job_id: str, user_id: int) -> Dict[str, Any]:
        job = self.load(job_id)
        if not job or int(job.get("user_id") or 0) != int(user_id):
            return {"error": "Job not found."}

        stats = _stats()
        base = {
            "job_id": job_id,
            "kind": job.get("kind"),
            "queue": stats,
        }

        if self.marker_exists(job_id, "failed"):
            failed = self._download_json(self._path(job_id, "failed")) or {}
            return {**base, "status": "failed", "error": failed.get("error") or "Generation failed."}
        if self.marker_exists(job_id, "done"):
            done = self._download_json(self._path(job_id, "done")) or {}
            return {**base, "status": "done", **done}
        if self.marker_exists(job_id, "processing"):
            return {**base, "status": "processing"}
        if self.marker_exists(job_id, "queued"):
            queued = self._download_json(self._path(job_id, "queued")) or {}
            return {**base, "status": "queued", "queue_ahead": queued.get("queue_ahead", 0)}
        return {**base, "status": "pending"}

    def start(self, job_id: str, worker: Callable[[], dict]) -> None:
        app = self.app

        def _run() -> None:
            global _active, _waiting
            acquired = False
            key_token = None
            with app.app_context():
                try:
                    with _stats_lock:
                        _waiting += 1
                        ahead = max(0, _active + _waiting - 1 - MAX_CONCURRENT)
                    self.mark(job_id, "queued", {
                        "queued_at": datetime.datetime.utcnow().isoformat(),
                        "queue_ahead": ahead,
                    })

                    _slot_sem.acquire()
                    acquired = True
                    with _stats_lock:
                        _waiting -= 1
                        _active += 1
                        slot = _active - 1
                    key_token = use_key(key_for_slot(slot))
                    self.mark(
                        job_id,
                        "processing",
                        {"started_at": datetime.datetime.utcnow().isoformat()},
                    )
                    result = worker()
                    self.mark(job_id, "done", result)
                except Exception as exc:
                    app.logger.exception("studio job %s failed", job_id)
                    self.mark(job_id, "failed", {"error": str(exc)[:500]})
                finally:
                    if key_token is not None:
                        reset_key(key_token)
                    if acquired:
                        with _stats_lock:
                            _active = max(0, _active - 1)
                        _slot_sem.release()
                    else:
                        with _stats_lock:
                            _waiting = max(0, _waiting - 1)

        threading.Thread(target=_run, name=f"studio-job-{job_id[:8]}", daemon=True).start()