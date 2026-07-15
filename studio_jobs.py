"""Studio generation jobs — Postgres queue + optional inline threads (dev)."""

from __future__ import annotations

import datetime
import json
import os
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

from xai_keys import key_for_slot, max_concurrent_jobs, next_key, reset_key, use_key

PREFIX = "studio-gen"

# Single-image / light jobs — may use reserved fast-lane slots so they are not
# stuck behind multi-minute video/arena/pack work (P0 PERF 2026-07).
FAST_LANE_KINDS = frozenset({
    "image",
    "character_one",
    "character_precision_seed",
    "character_refine",
    "princess_image",
    "picture_logo",
    "trading_card",
    "api_image",
    "motion_save_background",
    "motion_build_character_preview",
})


def _resolve_max_slots() -> int:
    """Scale worker slots to the media key pool.

    Priority: STUDIO_JOB_SLOTS → STUDIO_MAX_CONCURRENT_JOBS → min(keys, 15).
    Cap 25 (full key pool); floor 1. Default target min(keys, 15) so a 25-key
    pool runs 15 parallel gens instead of a stale 5-slot bottleneck.
    """
    for env_name in ("STUDIO_JOB_SLOTS", "STUDIO_MAX_CONCURRENT_JOBS"):
        raw = (os.getenv(env_name) or "").strip()
        if raw.isdigit():
            return max(1, min(int(raw), 25))
    try:
        from xai_keys import load_xai_keys

        n_keys = len(load_xai_keys() or [])
    except Exception:
        n_keys = 0
    if n_keys > 0:
        return max(1, min(n_keys, 15))
    try:
        return max(1, min(int(max_concurrent_jobs()), 15))
    except Exception:
        return 5


def _resolve_fast_lane_slots(max_slots: int) -> int:
    """Slots reserved for FAST_LANE_KINDS only (single-image path).

    Env FAST_LANE_SLOTS overrides. Default: max(2, min(4, max_slots // 4)).
    """
    raw = (os.getenv("FAST_LANE_SLOTS") or "").strip()
    if raw.isdigit():
        n = int(raw)
        return max(0, min(n, max(0, max_slots - 1)))
    if max_slots <= 2:
        return 0
    return max(2, min(4, max_slots // 4))


MAX_CONCURRENT = _resolve_max_slots()


def _queue_backend() -> str:
    return (os.getenv("STUDIO_QUEUE_BACKEND") or "postgres").strip().lower()


def _inline_workers() -> bool:
    raw = (os.getenv("STUDIO_INLINE_WORKERS") or "").strip().lower()
    if raw in ("1", "true", "yes"):
        return True
    if raw in ("0", "false", "no"):
        return False
    # Default: inline only when using legacy storage queue (local dev).
    return _queue_backend() == "storage"


class StudioJobRunner:
    def __init__(self, supabase, flask_app):
        self.supabase = supabase
        self.app = flask_app
        self.max_slots = _resolve_max_slots()
        self.fast_lane_slots = _resolve_fast_lane_slots(self.max_slots)
        # Heavy jobs limited to (max_slots - fast_lane); light jobs use any slot.
        self._heavy_cap = max(1, self.max_slots - self.fast_lane_slots)
        self._slot_sem = threading.BoundedSemaphore(max(1, self.max_slots))
        self._heavy_sem = threading.BoundedSemaphore(self._heavy_cap)
        self._active = 0
        self._waiting = 0
        self._active_heavy = 0
        self._stats_lock = threading.Lock()
        self._postgres_ok: Optional[bool] = None
        try:
            self.app.logger.info(
                "studio_jobs slots max=%s heavy_cap=%s fast_lane=%s backend=%s inline=%s",
                self.max_slots,
                self._heavy_cap,
                self.fast_lane_slots,
                _queue_backend(),
                _inline_workers(),
            )
        except Exception:
            pass

    def _use_postgres(self) -> bool:
        if _queue_backend() != "postgres":
            return False
        if self._postgres_ok is False:
            return False
        if self._postgres_ok is True:
            return True
        try:
            self.supabase.table("generation_jobs").select("id").limit(1).execute()
            self._postgres_ok = True
            return True
        except Exception:
            self.app.logger.warning(
                "generation_jobs table missing — run migrations/20260710_generation_jobs.sql; "
                "falling back to storage queue"
            )
            self._postgres_ok = False
            return False

    def _stats(self) -> Dict[str, int]:
        stats = {
            "active": 0,
            "waiting": 0,
            "max_concurrent": self.max_slots,
            "fast_lane_slots": self.fast_lane_slots,
            "heavy_cap": self._heavy_cap,
        }
        if self._use_postgres():
            try:
                pending = self.supabase.table("generation_jobs").select("id", count="exact").eq(
                    "status", "pending"
                ).execute()
                processing = self.supabase.table("generation_jobs").select("id", count="exact").eq(
                    "status", "processing"
                ).execute()
                stats["waiting"] = int(getattr(pending, "count", None) or 0)
                stats["active"] = int(getattr(processing, "count", None) or 0)
                with self._stats_lock:
                    stats["active_heavy"] = self._active_heavy
                return stats
            except Exception:
                pass
        with self._stats_lock:
            stats["active"] = self._active
            stats["waiting"] = self._waiting
            stats["active_heavy"] = self._active_heavy
        return stats

    def _is_fast_kind(self, kind: str) -> bool:
        return (kind or "") in FAST_LANE_KINDS

    def _acquire_slot(self, kind: str) -> bool:
        """Acquire concurrency slot. Returns whether heavy_sem was taken."""
        heavy = not self._is_fast_kind(kind)
        if heavy:
            self._heavy_sem.acquire()
        self._slot_sem.acquire()
        if heavy:
            with self._stats_lock:
                self._active_heavy += 1
        return heavy

    def _release_slot(self, heavy_acquired: bool) -> None:
        if heavy_acquired:
            with self._stats_lock:
                self._active_heavy = max(0, self._active_heavy - 1)
            try:
                self._heavy_sem.release()
            except Exception:
                pass
        try:
            self._slot_sem.release()
        except Exception:
            pass

    # --- storage backend (legacy / local dev) ---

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

    def _create_storage(self, user_id: int, kind: str, payload: dict) -> str:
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

    def _status_storage(self, job_id: str, user_id: int) -> Dict[str, Any]:
        job = self._download_json(self._path(job_id))
        if not job or int(job.get("user_id") or 0) != int(user_id):
            return {"error": "Job not found."}

        stats = self._stats()
        base = {"job_id": job_id, "kind": job.get("kind"), "queue": stats}

        if self._download_json(self._path(job_id, "failed")):
            failed = self._download_json(self._path(job_id, "failed")) or {}
            return {**base, "status": "failed", "error": failed.get("error") or "Generation failed."}
        if self._download_json(self._path(job_id, "done")):
            done = self._download_json(self._path(job_id, "done")) or {}
            return {**base, "status": "done", **done}
        if self._download_json(self._path(job_id, "processing")):
            return {**base, "status": "processing"}
        if self._download_json(self._path(job_id, "queued")):
            queued = self._download_json(self._path(job_id, "queued")) or {}
            return {**base, "status": "queued", "queue_ahead": queued.get("queue_ahead", 0)}
        return {**base, "status": "pending"}

    # --- postgres backend ---

    def _create_postgres(self, user_id: int, kind: str, payload: dict) -> str:
        row = self.supabase.table("generation_jobs").insert({
            "user_id": user_id,
            "kind": kind,
            "payload": payload,
            "status": "pending",
        }).execute()
        data = (row.data or [{}])[0]
        job_id = str(data.get("id") or "")
        if not job_id:
            raise RuntimeError("Failed to enqueue generation job.")
        return job_id

    def _queue_ahead_postgres(self, job_id: str) -> int:
        try:
            res = self.supabase.rpc("studio_queue_ahead", {"p_job_id": job_id}).execute()
            if res.data is not None:
                return int(res.data)
        except Exception:
            pass
        try:
            job = self.supabase.table("generation_jobs").select("created_at").eq("id", job_id).single().execute()
            created = (job.data or {}).get("created_at")
            if not created:
                return 0
            pending = self.supabase.table("generation_jobs").select("id", count="exact").eq(
                "status", "pending"
            ).lt("created_at", created).execute()
            return int(getattr(pending, "count", None) or 0)
        except Exception:
            return 0

    def _status_postgres(self, job_id: str, user_id: int) -> Dict[str, Any]:
        try:
            res = self.supabase.table("generation_jobs").select("*").eq("id", job_id).single().execute()
        except Exception:
            return {"error": "Job not found."}
        job = res.data or {}
        if int(job.get("user_id") or 0) != int(user_id):
            return {"error": "Job not found."}

        stats = self._stats()
        base = {
            "job_id": job_id,
            "kind": job.get("kind"),
            "queue": stats,
        }
        status = job.get("status") or "pending"
        if status == "done":
            result = job.get("result") or {}
            if isinstance(result, str):
                try:
                    result = json.loads(result)
                except Exception:
                    result = {}
            return {**base, "status": "done", **result}
        if status == "failed":
            return {**base, "status": "failed", "error": job.get("error") or "Generation failed."}
        if status == "processing":
            return {**base, "status": "processing"}
        if status == "pending":
            ahead = self._queue_ahead_postgres(job_id)
            st = "queued" if ahead > 0 else "pending"
            return {**base, "status": st, "queue_ahead": ahead}
        return {**base, "status": status}

    def _finish_postgres(self, job_id: str, *, result: Optional[dict] = None, error: Optional[str] = None) -> None:
        patch = {"finished_at": datetime.datetime.utcnow().isoformat()}
        if error:
            patch.update({"status": "failed", "error": error[:500]})
        else:
            patch.update({"status": "done", "result": result or {}})
        self.supabase.table("generation_jobs").update(patch).eq("id", job_id).execute()

    def _requeue_pending(self, job_id: str) -> None:
        """Return a mis-claimed job to pending (fast-lane slot got a heavy job)."""
        try:
            self.supabase.table("generation_jobs").update({
                "status": "pending",
                "started_at": None,
            }).eq("id", job_id).execute()
        except Exception as exc:
            try:
                self.app.logger.warning("requeue_pending %s failed: %s", job_id, exc)
            except Exception:
                pass

    # --- public API ---

    def create(self, user_id: int, kind: str, payload: dict) -> str:
        if self._use_postgres():
            return self._create_postgres(user_id, kind, payload)
        return self._create_storage(user_id, kind, payload)

    def load(self, job_id: str) -> Optional[dict]:
        if self._use_postgres():
            try:
                res = self.supabase.table("generation_jobs").select("*").eq("id", job_id).single().execute()
                return res.data
            except Exception:
                return None
        return self._download_json(self._path(job_id))

    def mark(self, job_id: str, suffix: str, data: dict) -> None:
        if self._use_postgres():
            return
        self._upload(self._path(job_id, suffix), data)

    def marker_exists(self, job_id: str, suffix: str) -> bool:
        if self._use_postgres():
            return False
        return self._download_json(self._path(job_id, suffix)) is not None

    def status(self, job_id: str, user_id: int) -> Dict[str, Any]:
        if self._use_postgres():
            return self._status_postgres(job_id, user_id)
        return self._status_storage(job_id, user_id)

    def start(self, job_id: str, worker: Callable[[], dict]) -> None:
        # External worker fleet owns postgres jobs only when inline is explicitly off
        # AND the generation_jobs table is live. Otherwise process here (inline slot pool).
        if self._use_postgres() and not _inline_workers():
            return
        kind = ""
        try:
            job = self.load(job_id) or {}
            kind = job.get("kind") or ""
        except Exception:
            kind = ""
        self._start_inline(job_id, worker, kind=kind)

    def _start_inline(self, job_id: str, worker: Callable[[], dict], kind: str = "") -> None:
        app = self.app
        use_pg = self._use_postgres()

        def _run() -> None:
            acquired = False
            heavy_acquired = False
            key_token = None
            timer = None
            timer_token = None
            with app.app_context():
                try:
                    from gen_timing import GenTimer, bind_timer, key_tail, reset_timer

                    job_row = self.load(job_id) or {}
                    job_kind = kind or job_row.get("kind") or ""
                    user_id = int(job_row.get("user_id") or 0)
                    payload = job_row.get("payload") or {}
                    if isinstance(payload, str):
                        try:
                            payload = json.loads(payload)
                        except Exception:
                            payload = {}
                    enq_mono = payload.get("_enqueued_mono")
                    try:
                        enq_mono = float(enq_mono) if enq_mono is not None else None
                    except (TypeError, ValueError):
                        enq_mono = None

                    timer = GenTimer(
                        job_kind, job_id=job_id, user_id=user_id, enqueued_mono=enq_mono
                    )
                    if enq_mono is None:
                        timer.mark("enqueued")
                    timer_token = bind_timer(timer)

                    with self._stats_lock:
                        self._waiting += 1
                        ahead = max(0, self._active + self._waiting - 1 - self.max_slots)
                    stats = self._stats()
                    timer.set(
                        queue_depth=stats.get("waiting", ahead),
                        busy_slots=stats.get("active", 0),
                        max_slots=self.max_slots,
                        fast_lane_slots=self.fast_lane_slots,
                        heavy=not self._is_fast_kind(job_kind),
                    )
                    if use_pg:
                        try:
                            self.supabase.table("generation_jobs").update({
                                "status": "pending",
                            }).eq("id", job_id).eq("status", "pending").execute()
                        except Exception:
                            pass
                    else:
                        self.mark(job_id, "queued", {
                            "queued_at": datetime.datetime.utcnow().isoformat(),
                            "queue_ahead": ahead,
                        })

                    heavy_acquired = self._acquire_slot(job_kind)
                    acquired = True
                    with self._stats_lock:
                        self._waiting -= 1
                        self._active += 1
                        slot = self._active - 1
                    # Round-robin across ALL keys (not always keys[0] for sequential gens)
                    media_key = next_key()
                    key_token = use_key(media_key)
                    timer.mark(
                        "claimed",
                        slot=slot,
                        key_tail=key_tail(media_key),
                        queue_depth=self._stats().get("waiting", 0),
                        busy_slots=self._stats().get("active", 0),
                    )
                    if use_pg:
                        try:
                            self.supabase.table("generation_jobs").update({
                                "status": "processing",
                                "started_at": datetime.datetime.utcnow().isoformat(),
                                "key_slot": slot,
                            }).eq("id", job_id).execute()
                        except Exception:
                            pass
                    else:
                        self.mark(job_id, "processing", {
                            "started_at": datetime.datetime.utcnow().isoformat(),
                        })
                    result = worker()
                    timing_payload = timer.finish("done")
                    if isinstance(result, dict):
                        result = dict(result)
                        result["_timing"] = timing_payload
                    if use_pg:
                        self._finish_postgres(job_id, result=result if isinstance(result, dict) else {"result": result})
                    else:
                        self.mark(job_id, "done", result if isinstance(result, dict) else {"result": result})
                except Exception as exc:
                    app.logger.exception("studio job %s failed", job_id)
                    try:
                        if timer is not None:
                            timer.set(error=str(exc)[:200])
                            timer.finish("failed")
                    except Exception:
                        pass
                    if use_pg:
                        self._finish_postgres(job_id, error=str(exc)[:500])
                    else:
                        self.mark(job_id, "failed", {"error": str(exc)[:500]})
                finally:
                    if timer_token is not None:
                        try:
                            reset_timer(timer_token)
                        except Exception:
                            pass
                    if key_token is not None:
                        reset_key(key_token)
                    if acquired:
                        with self._stats_lock:
                            self._active = max(0, self._active - 1)
                        self._release_slot(heavy_acquired)
                    else:
                        with self._stats_lock:
                            self._waiting = max(0, self._waiting - 1)

        threading.Thread(target=_run, name=f"studio-job-{job_id[:8]}", daemon=True).start()

    def _dispatch(self, kind: str, user_id: int, payload: dict) -> dict:
        from studio_task_handlers import dispatch
        return dispatch(kind, user_id, payload)

    def _process_claimed(self, job: dict, worker_id: str, slot: int) -> None:
        job_id = str(job.get("id") or "")
        user_id = int(job.get("user_id") or 0)
        kind = job.get("kind") or ""
        payload = job.get("payload") or {}
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                payload = {}

        key_token = None
        timer = None
        timer_token = None
        heavy_acquired = False
        slot_held = False
        with self.app.app_context():
            try:
                from gen_timing import GenTimer, bind_timer, key_tail, reset_timer

                enq_mono = payload.get("_enqueued_mono")
                try:
                    enq_mono = float(enq_mono) if enq_mono is not None else None
                except (TypeError, ValueError):
                    enq_mono = None

                timer = GenTimer(kind, job_id=job_id, user_id=user_id, enqueued_mono=enq_mono)
                if enq_mono is None:
                    timer.mark("enqueued")
                timer_token = bind_timer(timer)

                # Fast-lane: heavy jobs must not consume reserved light slots.
                # Slot index < fast_lane_slots is light-only when fast_lane > 0.
                is_fast_job = self._is_fast_kind(kind)
                if self.fast_lane_slots > 0 and slot < self.fast_lane_slots and not is_fast_job:
                    timer.set(requeued=1, reason="fast_lane_slot_heavy")
                    timer.finish("requeued")
                    self._requeue_pending(job_id)
                    return

                # Also enforce heavy_cap via semaphore (inline + worker shared counts)
                heavy_acquired = self._acquire_slot(kind)
                slot_held = True

                media_key = next_key()
                key_token = use_key(media_key)
                stats = self._stats()
                timer.mark(
                    "claimed",
                    slot=slot,
                    key_tail=key_tail(media_key),
                    worker_id=worker_id,
                    queue_depth=stats.get("waiting", 0),
                    busy_slots=stats.get("active", 0),
                    max_slots=self.max_slots,
                    fast_lane_slots=self.fast_lane_slots,
                    heavy=not is_fast_job,
                )
                try:
                    self.supabase.table("generation_jobs").update({"key_slot": slot}).eq("id", job_id).execute()
                except Exception:
                    pass
                result = self._dispatch(kind, user_id, payload)
                timing_payload = timer.finish("done")
                if isinstance(result, dict):
                    result = dict(result)
                    result["_timing"] = timing_payload
                self._finish_postgres(job_id, result=result)
            except Exception as exc:
                self.app.logger.exception("worker %s job %s failed", worker_id, job_id)
                try:
                    if timer is not None:
                        timer.set(error=str(exc)[:200])
                        timer.finish("failed")
                except Exception:
                    pass
                self._finish_postgres(job_id, error=str(exc))
            finally:
                if timer_token is not None:
                    try:
                        reset_timer(timer_token)
                    except Exception:
                        pass
                if key_token is not None:
                    reset_key(key_token)
                if slot_held:
                    self._release_slot(heavy_acquired)

    def _claim_postgres(self, worker_id: str) -> Optional[dict]:
        try:
            res = self.supabase.rpc("claim_studio_job", {"p_worker_id": worker_id}).execute()
            data = res.data
            if not data:
                return None
            if isinstance(data, list):
                return data[0] if data else None
            return data
        except Exception as exc:
            self.app.logger.warning("claim_studio_job failed: %s", exc)
            return None

    def _worker_loop(self, worker_id: str, slot: int) -> None:
        idle_sleep = float(os.getenv("STUDIO_WORKER_IDLE_SEC", "0.5"))
        while True:
            job = self._claim_postgres(worker_id)
            if not job:
                time.sleep(idle_sleep)
                continue
            self._process_claimed(job, worker_id, slot)

    def run_worker_pool(self, worker_id: str) -> None:
        if not self._use_postgres():
            raise RuntimeError("Worker requires STUDIO_QUEUE_BACKEND=postgres and generation_jobs table.")

        threads: List[threading.Thread] = []
        for slot in range(self.max_slots):
            t = threading.Thread(
                target=self._worker_loop,
                args=(worker_id, slot),
                name=f"studio-worker-{slot}",
                daemon=True,
            )
            t.start()
            threads.append(t)

        try:
            self.app.logger.info(
                "studio worker pool up worker=%s slots=%s heavy_cap=%s fast_lane=%s",
                worker_id, self.max_slots, self._heavy_cap, self.fast_lane_slots,
            )
        except Exception:
            pass

        while True:
            time.sleep(60)
