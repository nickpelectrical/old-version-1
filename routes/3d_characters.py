"""3D character generation via PoYo Meshy-6 + per-user GLB library."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from flask import Blueprint, current_app, jsonify, request, send_from_directory
from flask_login import current_user, login_required

from poyo_client import (
    PoyoError,
    create_image_to_3d_task,
    download_url_to_path,
    get_task_status,
    is_configured,
    is_mock,
    poyo_model,
)

logger = logging.getLogger(__name__)

bp = Blueprint("p3d_characters", __name__, url_prefix="/api/3d")

_jobs_lock = threading.Lock()
_jobs: dict[str, dict[str, Any]] = {}

_SAFE_NAME = re.compile(r"[^a-zA-Z0-9._-]+")


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _user_id() -> str:
    return str(getattr(current_user, "id", "0"))


def _library_path() -> Path:
    root = Path(current_app.root_path)
    p = root / "data" / "user_3d_characters.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("{\"users\": {}}\n", encoding="utf-8")
    return p


def _read_library() -> dict[str, Any]:
    path = _library_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"users": {}}
        data.setdefault("users", {})
        return data
    except Exception:
        return {"users": {}}


def _write_library(data: dict[str, Any]) -> None:
    path = _library_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(path)


def _user_asset_dir(user_id: str) -> Path:
    root = Path(current_app.root_path) / "static" / "user_3d" / _SAFE_NAME.sub("_", user_id)[:64]
    root.mkdir(parents=True, exist_ok=True)
    return root


def _public_character(c: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": c.get("id"),
        "name": c.get("name") or "Character",
        "glb_url": c.get("glb_url") or c.get("model_url") or "",
        "thumbnail_url": c.get("thumbnail_url") or c.get("poster_url") or "",
        "source": c.get("source") or "meshy-6",
        "created_at": c.get("created_at"),
        "rigged": bool(c.get("rigged", True)),
        "poyo_task_id": c.get("poyo_task_id"),
    }


def _append_character(user_id: str, character: dict[str, Any]) -> dict[str, Any]:
    lib = _read_library()
    users = lib.setdefault("users", {})
    bucket = users.setdefault(str(user_id), {"characters": []})
    chars = bucket.setdefault("characters", [])
    chars.insert(0, character)
    # cap library size per user
    bucket["characters"] = chars[:100]
    _write_library(lib)
    return character


def _get_job(job_id: str) -> dict[str, Any] | None:
    with _jobs_lock:
        job = _jobs.get(job_id)
        return dict(job) if job else None


def _update_job(job_id: str, **fields: Any) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)
        if not job:
            return
        job.update(fields)
        job["updated_at"] = time.time()


def _resolve_image_to_data_uri(image_url: str | None, file_storage) -> str:
    """Return a data URI or passthrough https URL for PoYo."""
    if file_storage and getattr(file_storage, "filename", None):
        raw = file_storage.read()
        if not raw:
            raise ValueError("Empty image upload")
        if len(raw) > 12 * 1024 * 1024:
            raise ValueError("Image too large (max 12MB)")
        mime = file_storage.mimetype or "image/png"
        if mime not in ("image/png", "image/jpeg", "image/jpg", "image/webp", "image/gif"):
            mime = "image/png"
        import base64

        b64 = base64.b64encode(raw).decode("ascii")
        return f"data:{mime};base64,{b64}"

    if not image_url or not str(image_url).strip():
        raise ValueError("Provide image file or image_url")

    image_url = str(image_url).strip()
    if image_url.startswith("data:image/"):
        return image_url

    parsed = urlparse(image_url)
    # Local /static path → read from disk as data URI (PoYo needs fetchable or data)
    if image_url.startswith("/static/") or (
        parsed.path.startswith("/static/") and not parsed.scheme
    ):
        rel = image_url[1:] if image_url.startswith("/") else image_url
        # strip query
        rel = rel.split("?", 1)[0]
        disk = Path(current_app.root_path) / rel
        if not disk.is_file():
            raise ValueError(f"Local image not found: {image_url}")
        raw = disk.read_bytes()
        ext = disk.suffix.lower()
        mime = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".gif": "image/gif",
        }.get(ext, "image/png")
        import base64

        return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"

    if parsed.scheme in ("http", "https"):
        return image_url

    raise ValueError("image_url must be https:// or /static/… path or data URI")


def _worker(app, job_id: str, user_id: str, image_ref: str, name: str, rig: bool) -> None:
    with app.app_context():
        try:
            _update_job(job_id, status="running", message="Submitting to PoYo Meshy-6…", progress=5)
            created = create_image_to_3d_task(image_url=image_ref, enable_animation=rig)
            poyo_task_id = str(created.get("id") or created.get("task_id") or "")
            if not poyo_task_id:
                raise PoyoError("PoYo create returned no task id")
            _update_job(
                job_id,
                poyo_task_id=poyo_task_id,
                message="Meshy-6 generating mesh (often several minutes)…",
                progress=15,
            )

            # Poll up to ~12 minutes
            deadline = time.time() + 12 * 60
            model_url = None
            last_status = ""
            while time.time() < deadline:
                st = get_task_status(poyo_task_id)
                status = str(st.get("status") or "").lower()
                last_status = status
                prog = st.get("progress")
                msg = st.get("error") or st.get("message") or f"Meshy-6 status: {status or 'pending'}"
                fields: dict[str, Any] = {"message": str(msg)[:240], "poyo_status": status}
                if isinstance(prog, (int, float)):
                    fields["progress"] = max(15, min(90, int(prog)))
                _update_job(job_id, **fields)

                if status in {"success", "succeeded", "completed", "complete", "done"}:
                    model_url = (
                        st.get("model_url")
                        or st.get("glb_url")
                        or (st.get("output") or {}).get("model")
                        or (st.get("result") or {}).get("model_url")
                    )
                    # nested data
                    if not model_url and isinstance(st.get("data"), dict):
                        model_url = st["data"].get("model_url") or st["data"].get("glb_url")
                    break
                if status in {"failed", "error", "canceled", "cancelled"}:
                    raise PoyoError(str(st.get("error") or st.get("message") or f"Task {status}"))
                time.sleep(3.0)

            if not model_url:
                raise PoyoError(
                    f"Meshy-6 finished without model_url (last status={last_status or 'timeout'})"
                )

            _update_job(job_id, status="running", message="Downloading GLB…", progress=92)
            dest_dir = _user_asset_dir(user_id)
            fname = f"{job_id}.glb"
            dest = dest_dir / fname
            download_url_to_path(str(model_url), dest)
            public_url = f"/static/user_3d/{_SAFE_NAME.sub('_', user_id)[:64]}/{fname}"

            character = {
                "id": job_id,
                "name": name,
                "glb_url": public_url,
                "source_model_url": str(model_url)[:500],
                "source": "meshy-6",
                "poyo_task_id": poyo_task_id,
                "rigged": rig,
                "created_at": _utc_now(),
                "user_id": user_id,
            }
            _append_character(user_id, character)
            _update_job(
                job_id,
                status="done",
                message="3D character ready",
                progress=100,
                glb_url=public_url,
                character=_public_character(character),
            )
        except Exception as e:
            logger.exception("3d generate job %s failed", job_id)
            _update_job(
                job_id,
                status="failed",
                error=str(e)[:500],
                message=str(e)[:240],
                progress=0,
            )


@bp.get("/generate-character/config")
def generate_config():
    """Public-ish config probe for the /3d panel (no secrets)."""
    return jsonify(
        {
            "configured": is_configured(),
            "mock": is_mock(),
            "model": poyo_model(),
            "provider": "poyo",
            "message": (
                "PoYo Meshy-6 ready"
                if is_configured()
                else "POYO_API_KEY not set — generation disabled until key is on Render"
            ),
        }
    )


@bp.get("/characters")
@bp.get("/my-characters")
@login_required
def list_user_characters():
    """List default-eligible user GLBs for the /3d roster picker.

    /api/3d/characters — canonical
    /api/3d/my-characters — alias (task 8 / character-as-player)
    """
    uid = _user_id()
    lib = _read_library()
    chars = lib.get("users", {}).get(str(uid), {}).get("characters") or []
    out = [_public_character(c) for c in chars if c.get("glb_url") or c.get("model_url")]
    return jsonify({"ok": True, "characters": out})


@bp.post("/generate-character")
@login_required
def generate_character():
    if not is_configured():
        return jsonify(
            {
                "error": "POYO_API_KEY not configured",
                "message": "Set POYO_API_KEY on Render to enable Meshy-6 generation.",
            }
        ), 503

    name = "Meshy Character"
    rig = True
    image_url = None
    file_storage = None

    if request.content_type and "multipart/form-data" in request.content_type:
        name = (request.form.get("name") or name).strip()[:80] or name
        rig = str(request.form.get("rig", "true")).lower() not in {"0", "false", "no"}
        image_url = request.form.get("image_url") or request.form.get("image")
        file_storage = request.files.get("image") or request.files.get("file")
    else:
        data = request.get_json(silent=True) or {}
        name = str(data.get("name") or name).strip()[:80] or name
        rig = bool(data.get("rig", True))
        image_url = data.get("image_url") or data.get("image")

    # Mock path with no image still works (poyo_client ignores image)
    try:
        if is_mock() and not file_storage and not image_url:
            image_ref = "https://example.com/mock-character.png"
        else:
            image_ref = _resolve_image_to_data_uri(image_url, file_storage)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.exception("image resolve failed")
        return jsonify({"error": f"Could not read image: {e}"}), 400

    job_id = uuid.uuid4().hex[:16]
    uid = _user_id()
    with _jobs_lock:
        _jobs[job_id] = {
            "id": job_id,
            "user_id": uid,
            "status": "queued",
            "message": "Queued",
            "progress": 0,
            "name": name,
            "created_at": time.time(),
            "updated_at": time.time(),
        }

    app = current_app._get_current_object()
    t = threading.Thread(
        target=_worker,
        args=(app, job_id, uid, image_ref, name, rig),
        daemon=True,
        name=f"poyo-meshy6-{job_id}",
    )
    t.start()

    # In mock mode the worker finishes almost instantly — brief wait for snappy UX
    if is_mock():
        for _ in range(20):
            job = _get_job(job_id)
            if job and job.get("status") in {"done", "failed"}:
                break
            time.sleep(0.05)
        job = _get_job(job_id) or {}
        if job.get("status") == "done":
            return jsonify(
                {
                    "ok": True,
                    "job_id": job_id,
                    "status": "done",
                    "glb_url": job.get("glb_url"),
                    "character": job.get("character"),
                    "message": "Mock character ready",
                }
            )
        if job.get("status") == "failed":
            return jsonify({"error": job.get("error") or "failed", "job_id": job_id}), 500

    return jsonify(
        {
            "ok": True,
            "job_id": job_id,
            "status": "queued",
            "message": "Meshy-6 task started — poll GET /api/3d/generate-character/<job_id>",
            "poll_url": f"/api/3d/generate-character/{job_id}",
        }
    ), 202


@bp.get("/generate-character/<job_id>")
@login_required
def generate_character_status(job_id: str):
    job = _get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    if str(job.get("user_id")) != _user_id() and not getattr(current_user, "is_admin", False):
        return jsonify({"error": "Forbidden"}), 403

    status = job.get("status") or "unknown"
    body: dict[str, Any] = {
        "job_id": job_id,
        "status": status,
        "message": job.get("message"),
        "progress": job.get("progress", 0),
        "poyo_task_id": job.get("poyo_task_id"),
        "poyo_status": job.get("poyo_status"),
    }
    if status == "done":
        body["glb_url"] = job.get("glb_url")
        body["character"] = job.get("character")
    if status == "failed":
        body["error"] = job.get("error") or job.get("message")
    return jsonify(body)


def init_app(app) -> None:
    """Register blueprint + ensure library file exists."""
    # Avoid double-register
    if "p3d_characters" not in app.blueprints:
        app.register_blueprint(bp)
    try:
        with app.app_context():
            _library_path()
    except Exception:
        logger.exception("3d characters library init failed")
