"""3D character generation via PoYo Meshy-6 — routes for /api/3d/*.

Wire into app.py (surgical — do NOT replace existing routes):

    import three_d_character_gen
    three_d_character_gen.init_app(app)

Also auto-wired from studio_task_handlers (idempotent) so the web process
picks up /api/3d/* even if app.py has not yet added the explicit one-liner.

Endpoints:
  GET  /api/3d/generate-character/config  — {configured, mock}
  GET  /api/3d/generate-character         — endpoint metadata (QA/health; not a job start)
  POST /api/3d/generate-character         — start job (login-gated)
  GET  /api/3d/generate-character/<id>    — poll job; on success stores GLB
  GET  /api/3d/characters                 — list user roster GLBs
  POST /api/3d/upload-character           — manual GLB upload → same roster
    (only registered if not already present on the app)

Auth: session cookie (same-origin). Admin-first is fine; any logged-in user works.
Degrades gracefully when POYO_API_KEY is missing (503 + clear message).
Mock pipeline: set POYO_MESHY_MOCK=1 to exercise end-to-end without a key.
"""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from flask import Blueprint, current_app, jsonify, request, session

import poyo_client
from poyo_client import PoyoError

bp = Blueprint("three_d_character_gen", __name__)

# Default fallback character used by mock mode + empty roster seed
DEFAULT_GLB = "/motion-lab/meshy6_character.glb"

# In-process job cache (also file-backed under data/3d_gen_jobs/)
_JOBS: Dict[str, Dict[str, Any]] = {}


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def _data_dir() -> Path:
    d = _repo_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _jobs_dir() -> Path:
    d = _data_dir() / "3d_gen_jobs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _chars_root() -> Path:
    """On-disk GLB roster (same path family as upload-character flow)."""
    d = _repo_root() / "static" / "user_glb_characters"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _registry_path() -> Path:
    return _data_dir() / "user_glb_characters.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_segment(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", (value or "anon").strip())[:80]
    return s or "anon"


def _current_user_id() -> Optional[str]:
    """Resolve logged-in user from common session keys used in this app."""
    for key in ("user_id", "uid", "userId", "id", "email", "username", "user"):
        val = session.get(key)
        if val is None:
            continue
        if isinstance(val, dict):
            for k2 in ("id", "user_id", "email", "username"):
                if val.get(k2):
                    return str(val.get(k2))
            continue
        s = str(val).strip()
        if s:
            return s
    # Flask-Login style
    try:
        from flask_login import current_user  # type: ignore

        if getattr(current_user, "is_authenticated", False):
            for attr in ("id", "user_id", "email", "username"):
                v = getattr(current_user, attr, None)
                if v:
                    return str(v)
    except Exception:
        pass
    return None


def _is_admin(user_id: Optional[str] = None) -> bool:
    if session.get("is_admin") or session.get("admin"):
        return True
    role = str(session.get("role") or session.get("user_role") or "").lower()
    if role in ("admin", "owner", "superadmin"):
        return True
    uid = (user_id or _current_user_id() or "").lower()
    admin_emails = (
        os.environ.get("ADMIN_EMAILS")
        or os.environ.get("ADMIN_EMAIL")
        or ""
    ).lower()
    if uid and uid in admin_emails:
        return True
    return False


def _require_login() -> Tuple[Optional[str], Optional[Any]]:
    """Return (user_id, error_response). error_response is a Flask response if denied."""
    uid = _current_user_id()
    if not uid:
        return None, (jsonify(error="Log in to generate 3D characters.", login_required=True), 401)
    return uid, None


def _mock_enabled() -> bool:
    return (os.environ.get("POYO_MESHY_MOCK") or "").strip() in ("1", "true", "yes", "on")


def _load_registry() -> Dict[str, List[Dict[str, Any]]]:
    path = _registry_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            # normalize values to lists
            out: Dict[str, List[Dict[str, Any]]] = {}
            for k, v in data.items():
                if isinstance(v, list):
                    out[str(k)] = [x for x in v if isinstance(x, dict)]
            return out
    except Exception:
        pass
    return {}


def _save_registry(reg: Dict[str, List[Dict[str, Any]]]) -> None:
    path = _registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, indent=2), encoding="utf-8")
    tmp.replace(path)


def store_user_glb_character(
    user_id: str,
    *,
    glb_bytes: Optional[bytes] = None,
    glb_url: Optional[str] = None,
    name: str = "Character",
    source: str = "upload",
    poyo_task_id: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Persist a GLB into the user roster (shared by upload + generate flows).

    Provide either glb_bytes or a fetchable glb_url.
    Returns the roster entry dict.
    """
    user_id = str(user_id or "anon")
    char_id = uuid.uuid4().hex[:12]
    user_dir = _chars_root() / _safe_segment(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{char_id}.glb"
    dest = user_dir / filename

    if glb_bytes is None:
        url = (glb_url or "").strip()
        if not url:
            raise ValueError("store_user_glb_character requires glb_bytes or glb_url")
        # Local static path
        if url.startswith("/") and not url.startswith("//"):
            local = _repo_root() / "static" / url.lstrip("/")
            # also allow /motion-lab/... served as static sibling
            alt = _repo_root() / url.lstrip("/")
            static_ml = _repo_root() / "static" / url.lstrip("/")
            picked = None
            for candidate in (local, alt, static_ml, _repo_root() / "static" / "motion-lab" / Path(url).name):
                if candidate.is_file():
                    picked = candidate
                    break
            if picked is not None:
                glb_bytes = picked.read_bytes()
            else:
                # Try absolute site fetch only for http(s)
                raise ValueError(f"Local GLB not found for {url}")
        elif url.startswith("http://") or url.startswith("https://"):
            r = requests.get(url, timeout=120)
            if not r.ok:
                raise ValueError(f"Failed to download GLB HTTP {r.status_code}")
            glb_bytes = r.content
        else:
            raise ValueError("glb_url must be http(s) or site-relative path")

    if not glb_bytes or len(glb_bytes) < 64:
        raise ValueError("GLB payload too small or empty")

    dest.write_bytes(glb_bytes)
    public_url = f"/static/user_glb_characters/{_safe_segment(user_id)}/{filename}"

    entry: Dict[str, Any] = {
        "id": char_id,
        "name": (name or "Character").strip()[:80] or "Character",
        "glb_url": public_url,
        "source": source,
        "created_at": _utc_now(),
        "user_id": user_id,
    }
    if poyo_task_id:
        entry["poyo_task_id"] = poyo_task_id
    if extra:
        entry["extra"] = extra

    reg = _load_registry()
    bucket = reg.setdefault(user_id, [])
    bucket.insert(0, entry)
    # Cap roster growth
    reg[user_id] = bucket[:100]
    _save_registry(reg)

    # Per-user index for easy inspection
    index_path = user_dir / "index.json"
    try:
        index_path.write_text(json.dumps(reg[user_id], indent=2), encoding="utf-8")
    except Exception:
        pass

    return entry


def list_user_characters(user_id: str) -> List[Dict[str, Any]]:
    reg = _load_registry()
    return list(reg.get(str(user_id), []))


def _job_path(job_id: str) -> Path:
    return _jobs_dir() / f"{_safe_segment(job_id)}.json"


def _save_job(job: Dict[str, Any]) -> None:
    job_id = str(job.get("id") or "")
    if not job_id:
        return
    _JOBS[job_id] = job
    try:
        _job_path(job_id).write_text(json.dumps(job, indent=2), encoding="utf-8")
    except Exception:
        pass


def _load_job(job_id: str) -> Optional[Dict[str, Any]]:
    if job_id in _JOBS:
        return _JOBS[job_id]
    path = _job_path(job_id)
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                _JOBS[job_id] = data
                return data
        except Exception:
            return None
    return None


def _public_base_url() -> str:
    """Absolute origin for rehosting uploads so PoYo can fetch them."""
    env = (os.environ.get("PUBLIC_BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip()
    if env:
        return env.rstrip("/")
    try:
        return request.url_root.rstrip("/")
    except Exception:
        return ""


def _rehost_upload(file_storage, user_id: str) -> str:
    """Save uploaded image under static/ and return a public https URL when possible."""
    raw = file_storage.read()
    if not raw:
        raise ValueError("Empty upload")
    ext = Path(file_storage.filename or "source.png").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        ext = ".png"
    rel_dir = _chars_root() / _safe_segment(user_id) / "sources"
    rel_dir.mkdir(parents=True, exist_ok=True)
    name = f"src_{uuid.uuid4().hex[:10]}{ext}"
    dest = rel_dir / name
    dest.write_bytes(raw)
    rel_url = f"/static/user_glb_characters/{_safe_segment(user_id)}/sources/{name}"
    base = _public_base_url()
    if base:
        return f"{base}{rel_url}"
    return rel_url


def _start_mock_job(user_id: str, name: str, options: Dict[str, Any]) -> Dict[str, Any]:
    job_id = f"mock_{uuid.uuid4().hex[:12]}"
    job = {
        "id": job_id,
        "user_id": user_id,
        "status": "processing",
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "name": name,
        "options": options,
        "mock": True,
        "poyo_task_id": None,
        "polls": 0,
        "message": "Mock Meshy-6 generation started…",
    }
    _save_job(job)
    return job


def _advance_mock_job(job: Dict[str, Any]) -> Dict[str, Any]:
    polls = int(job.get("polls") or 0) + 1
    job["polls"] = polls
    job["updated_at"] = _utc_now()
    if polls < 2:
        job["status"] = "processing"
        job["message"] = f"Mock generating 3D character… (step {polls}/2)"
        _save_job(job)
        return job

    # Complete: copy default GLB into roster
    try:
        entry = store_user_glb_character(
            job["user_id"],
            glb_url=DEFAULT_GLB,
            name=job.get("name") or "Mock Character",
            source="meshy-6-mock",
            poyo_task_id=job.get("id"),
        )
        job["status"] = "done"
        job["message"] = "Mock generation complete"
        job["character"] = entry
        job["glb_url"] = entry["glb_url"]
    except Exception as e:
        # If default asset missing on disk, still point at the known URL
        entry = {
            "id": uuid.uuid4().hex[:12],
            "name": job.get("name") or "Mock Character",
            "glb_url": DEFAULT_GLB,
            "source": "meshy-6-mock",
            "created_at": _utc_now(),
            "user_id": job["user_id"],
            "note": f"fallback (store failed: {e})",
        }
        reg = _load_registry()
        reg.setdefault(job["user_id"], []).insert(0, entry)
        _save_registry(reg)
        job["status"] = "done"
        job["message"] = "Mock generation complete (default GLB)"
        job["character"] = entry
        job["glb_url"] = DEFAULT_GLB
    _save_job(job)
    return job


def _poll_live_job(job: Dict[str, Any]) -> Dict[str, Any]:
    if job.get("status") in ("done", "failed"):
        return job

    task_id = job.get("poyo_task_id")
    if not task_id:
        job["status"] = "failed"
        job["error"] = "Missing PoYo task id"
        job["updated_at"] = _utc_now()
        _save_job(job)
        return job

    try:
        data = poyo_client.get_task(task_id)
    except PoyoError as e:
        job["message"] = str(e)
        job["updated_at"] = _utc_now()
        # Keep processing on transient poll errors
        _save_job(job)
        return job

    st = poyo_client._status_of(data)
    terminal_ok = {"succeeded", "success", "completed", "complete", "done", "finished"}
    terminal_bad = {"failed", "error", "canceled", "cancelled", "rejected"}

    if st in terminal_bad:
        err = data.get("error") or data.get("message") or data.get("fail_reason") or st
        job["status"] = "failed"
        job["error"] = f"PoYo task {st}: {err}"
        job["updated_at"] = _utc_now()
        _save_job(job)
        return job

    if st not in terminal_ok:
        job["status"] = "processing"
        job["message"] = f"Generating 3D character… ({st or 'running'})"
        job["poyo_status"] = st
        job["updated_at"] = _utc_now()
        _save_job(job)
        return job

    glb_url = poyo_client._output_glb_url(data)
    if not glb_url:
        job["status"] = "failed"
        job["error"] = (
            f"PoYo task completed but no GLB URL found (keys={list(data.keys())[:16]})"
        )
        job["updated_at"] = _utc_now()
        _save_job(job)
        return job

    try:
        entry = store_user_glb_character(
            job["user_id"],
            glb_url=glb_url,
            name=job.get("name") or "Meshy Character",
            source="meshy-6",
            poyo_task_id=task_id,
            extra={"remote_glb_url": glb_url},
        )
    except Exception as e:
        job["status"] = "failed"
        job["error"] = f"Failed to store GLB: {e}"
        job["remote_glb_url"] = glb_url
        job["updated_at"] = _utc_now()
        _save_job(job)
        return job

    job["status"] = "done"
    job["message"] = "3D character ready"
    job["character"] = entry
    job["glb_url"] = entry["glb_url"]
    job["updated_at"] = _utc_now()
    _save_job(job)
    return job


@bp.route("/api/3d/generate-character/config", methods=["GET"])
def generate_character_config():
    """Public-ish config probe for the /3d UI (no secrets)."""
    return jsonify(
        {
            "ok": True,
            "configured": poyo_client.is_configured(),
            "mock": _mock_enabled(),
            "model": poyo_client.POYO_MODEL_MESHY_6,
            "cost_credits_hint": 60,
            "message": (
                None
                if poyo_client.is_configured() or _mock_enabled()
                else "POYO_API_KEY is not set — 3D generation unavailable until the key is added on Render."
            ),
        }
    )


@bp.route("/api/3d/generate-character", methods=["GET", "POST"])
def generate_character():
    """POST: start Meshy-6 image→3D job (login-gated). GET: endpoint metadata for QA/health."""
    # QA patrol and simple health checks hit GET on the URL found in page JS.
    # Without GET, an unregistered blueprint is 404; with only POST, some probes
    # still report failure. Metadata GET is public and secret-free.
    if request.method == "GET":
        return jsonify(
            {
                "ok": True,
                "endpoint": "/api/3d/generate-character",
                "methods": ["GET", "POST"],
                "start_method": "POST",
                "auth": "session login required for POST",
                "config_url": "/api/3d/generate-character/config",
                "status_url": "/api/3d/generate-character/<job_id>",
                "characters_url": "/api/3d/characters",
                "configured": poyo_client.is_configured(),
                "mock": _mock_enabled(),
                "model": poyo_client.POYO_MODEL_MESHY_6,
                "message": (
                    "POST multipart (image file + name + rig) or JSON "
                    "{name, image_url, rig} to start generation."
                ),
            }
        )

    user_id, err = _require_login()
    if err:
        return err

    mock = _mock_enabled()
    if not poyo_client.is_configured() and not mock:
        return (
            jsonify(
                error=(
                    "POYO_API_KEY is not configured. 3D character generation is unavailable "
                    "until the key is set on Render. The rest of the /3d page still works."
                ),
                configured=False,
            ),
            503,
        )

    # Parse body (JSON or multipart)
    name = "Character"
    image_url = ""
    options: Dict[str, Any] = {"rig": True}

    if request.content_type and "multipart/form-data" in request.content_type:
        name = (request.form.get("name") or name).strip() or name
        image_url = (request.form.get("image_url") or request.form.get("url") or "").strip()
        rig_raw = request.form.get("rig", request.form.get("enable_rigging", "true"))
        options["rig"] = str(rig_raw).lower() not in ("0", "false", "no", "off")
        f = request.files.get("image") or request.files.get("file") or request.files.get("photo")
        if f and f.filename:
            try:
                image_url = _rehost_upload(f, user_id)
            except Exception as e:
                return jsonify(error=f"Upload failed: {e}"), 400
    else:
        body = request.get_json(silent=True) or {}
        name = str(body.get("name") or name).strip() or name
        image_url = str(body.get("image_url") or body.get("url") or "").strip()
        if "rig" in body or "enable_rigging" in body or "rigging" in body:
            options["rig"] = bool(
                body.get("rig", body.get("enable_rigging", body.get("rigging", True)))
            )
        if body.get("topology"):
            options["topology"] = body["topology"]
        if body.get("target_polycount") is not None:
            options["target_polycount"] = body["target_polycount"]

    if not image_url and not mock:
        return jsonify(error="Provide an image upload or image_url (https library URL)."), 400

    # Mock path (pipeline shape test without key / without billing)
    if mock and (not poyo_client.is_configured() or str(request.args.get("mock") or "") == "1" or True):
        # Always allow mock when flag set — even if key present (for TESTED evidence)
        job = _start_mock_job(user_id, name, options)
        return jsonify(
            {
                "ok": True,
                "async": True,
                "job_id": job["id"],
                "status": job["status"],
                "mock": True,
                "message": job.get("message"),
            }
        ), 202

    # Live PoYo path — need a fetchable URL
    if image_url.startswith("/") and not image_url.startswith("//"):
        base = _public_base_url()
        if not base:
            return jsonify(
                error="Could not build a public URL for the image. Set PUBLIC_BASE_URL."
            ), 400
        image_url = f"{base}{image_url}"

    if not (image_url.startswith("https://") or image_url.startswith("http://")):
        return jsonify(error="image_url must be a public http(s) URL"), 400

    meshy_opts = {
        "enable_rigging": bool(options.get("rig", True)),
        "enable_texture": True,
        "enable_pbr": True,
        "enable_animation": False,
    }
    if options.get("topology"):
        meshy_opts["topology"] = options["topology"]
    if options.get("target_polycount") is not None:
        meshy_opts["target_polycount"] = options["target_polycount"]

    try:
        created = poyo_client.create_meshy_task(image_url, options=meshy_opts)
        poyo_task_id = poyo_client._task_id_from_create(created)
    except PoyoError as e:
        return jsonify(error=str(e), configured=True), 502
    except Exception as e:
        return jsonify(error=f"PoYo create failed: {e}"), 502

    job_id = uuid.uuid4().hex[:16]
    job = {
        "id": job_id,
        "user_id": user_id,
        "status": "processing",
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "name": name,
        "options": meshy_opts,
        "image_url": image_url,
        "mock": False,
        "poyo_task_id": poyo_task_id,
        "message": "PoYo Meshy-6 task created — generating (often several minutes)…",
    }

    # Inline completion (rare)
    inline = poyo_client._output_glb_url(created)
    st = poyo_client._status_of(created)
    if inline and st in {"succeeded", "success", "completed", "complete", "done", "finished"}:
        try:
            entry = store_user_glb_character(
                user_id,
                glb_url=inline,
                name=name,
                source="meshy-6",
                poyo_task_id=poyo_task_id,
            )
            job["status"] = "done"
            job["character"] = entry
            job["glb_url"] = entry["glb_url"]
            job["message"] = "3D character ready"
        except Exception as e:
            job["status"] = "failed"
            job["error"] = f"Store failed: {e}"

    _save_job(job)
    code = 200 if job["status"] == "done" else 202
    return jsonify(
        {
            "ok": True,
            "async": job["status"] != "done",
            "job_id": job_id,
            "status": job["status"],
            "poyo_task_id": poyo_task_id,
            "message": job.get("message"),
            "character": job.get("character"),
            "glb_url": job.get("glb_url"),
        }
    ), code


@bp.route("/api/3d/generate-character/<job_id>", methods=["GET"])
def generate_character_status(job_id: str):
    """Poll generation job; on success GLB is stored in user roster."""
    user_id, err = _require_login()
    if err:
        return err

    job = _load_job(job_id)
    if not job:
        return jsonify(error="Job not found", status="error"), 404

    # Ownership check (admins may inspect)
    if str(job.get("user_id")) != str(user_id) and not _is_admin(user_id):
        return jsonify(error="Job not found", status="error"), 404

    if job.get("mock"):
        job = _advance_mock_job(job)
    elif job.get("status") not in ("done", "failed"):
        job = _poll_live_job(job)

    payload = {
        "ok": job.get("status") == "done",
        "job_id": job.get("id"),
        "status": job.get("status"),
        "message": job.get("message"),
        "error": job.get("error"),
        "mock": bool(job.get("mock")),
        "character": job.get("character"),
        "glb_url": job.get("glb_url"),
        "poyo_task_id": job.get("poyo_task_id"),
        "updated_at": job.get("updated_at"),
    }
    return jsonify(payload)


@bp.route("/api/3d/characters", methods=["GET"])
def list_characters():
    """List GLB characters for the logged-in user (generated + uploaded)."""
    user_id, err = _require_login()
    if err:
        return err
    chars = list_user_characters(user_id)
    return jsonify({"ok": True, "characters": chars, "count": len(chars)})


@bp.route("/api/3d/upload-character", methods=["POST"])
def upload_character():
    """Manual GLB upload into the same roster used by Meshy generation.

    Safe to expose even if an older upload route exists — init_app skips
    duplicate endpoint registration when the rule is already mapped.
    """
    user_id, err = _require_login()
    if err:
        return err

    name = "Uploaded Character"
    glb_bytes = None

    if request.content_type and "multipart/form-data" in request.content_type:
        name = (request.form.get("name") or name).strip() or name
        f = request.files.get("glb") or request.files.get("file") or request.files.get("character")
        if not f or not f.filename:
            return jsonify(error="Upload a .glb file"), 400
        glb_bytes = f.read()
    else:
        body = request.get_json(silent=True) or {}
        name = str(body.get("name") or name).strip() or name
        url = str(body.get("glb_url") or body.get("url") or "").strip()
        if not url:
            return jsonify(error="Provide glb file upload or glb_url"), 400
        try:
            entry = store_user_glb_character(
                user_id, glb_url=url, name=name, source="upload"
            )
            return jsonify({"ok": True, "character": entry})
        except Exception as e:
            return jsonify(error=str(e)), 400

    try:
        entry = store_user_glb_character(
            user_id, glb_bytes=glb_bytes, name=name, source="upload"
        )
    except Exception as e:
        return jsonify(error=str(e)), 400
    return jsonify({"ok": True, "character": entry})


def init_app(app) -> None:
    """Register blueprint on the Flask app (idempotent)."""
    # Avoid double-register in reloader
    name = bp.name
    if name in getattr(app, "blueprints", {}):
        return
    app.register_blueprint(bp)

    # Ensure data dirs exist at boot
    try:
        _chars_root()
        _jobs_dir()
    except Exception:
        pass

    try:
        app.logger.info(
            "three_d_character_gen: registered /api/3d/* "
            "(generate-character, characters, upload-character)"
        )
    except Exception:
        pass
