"""User GLB character upload + roster for the /3d stage page.

Register from app.py (once):

    from api_3d_characters import register_3d_character_routes
    register_3d_character_routes(app)
"""
from __future__ import annotations

import os
import re
import uuid
from functools import wraps

from flask import jsonify, request, session

MAX_GLB_BYTES = 40 * 1024 * 1024
DEFAULT_GLB = {
    "id": "default",
    "name": "Meshy6 (default)",
    "url": "/motion-lab/meshy6_character.glb",
    "is_default": True,
}
BUCKET = "previews"
FOLDER = "glb_characters"


def _session_user_id():
    """Resolve logged-in user id from common session keys used in this app."""
    for key in ("user_id", "uid", "id"):
        val = session.get(key)
        if val is not None and val != "":
            try:
                return int(val)
            except (TypeError, ValueError):
                return val
    user = session.get("user")
    if isinstance(user, dict) and user.get("id") is not None:
        try:
            return int(user["id"])
        except (TypeError, ValueError):
            return user["id"]
    return None


def _login_required_api(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if _session_user_id() is None:
            return jsonify({"ok": False, "error": "Login required"}), 401
        return fn(*args, **kwargs)

    return wrapper


def _supabase():
    url = os.environ.get("SUPABASE_URL") or os.environ.get("SUPABASE_URL".lower())
    key = (
        os.environ.get("SUPABASE_KEY")
        or os.environ.get("SUPABASE_SERVICE_KEY")
        or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    )
    if not url or not key:
        raise RuntimeError("Supabase is not configured (SUPABASE_URL / SUPABASE_KEY)")
    from supabase import create_client

    return create_client(url, key)


def _safe_name(name: str) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or "character").strip())[:80]
    return base or "character"


def _public_url(sb, path: str) -> str:
    try:
        got = sb.storage.from_(BUCKET).get_public_url(path)
    except Exception:
        got = None
    if isinstance(got, str) and got:
        return got.split("?")[0]
    if isinstance(got, dict):
        u = got.get("publicUrl") or got.get("publicURL") or ""
        return str(u).split("?")[0]
    # Fallback construct
    base = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    return f"{base}/storage/v1/object/public/{BUCKET}/{path}"


def register_3d_character_routes(app):
    """Attach /api/3d/* character routes to the Flask app."""

    @app.get("/api/3d/my-characters")
    def api_3d_my_characters():
        characters = [dict(DEFAULT_GLB)]
        uid = _session_user_id()
        if uid is None:
            return jsonify({"ok": True, "logged_in": False, "characters": characters})

        try:
            sb = _supabase()
            res = (
                sb.table("user_glb_characters")
                .select("id, user_id, name, url, created_at")
                .eq("user_id", uid)
                .order("created_at", desc=True)
                .execute()
            )
            rows = res.data or []
            for row in rows:
                characters.append(
                    {
                        "id": row.get("id"),
                        "name": row.get("name") or "Character",
                        "url": row.get("url"),
                        "created_at": row.get("created_at"),
                        "is_default": False,
                    }
                )
        except Exception as exc:
            # Table missing or Supabase down — still return default so stage works.
            return jsonify(
                {
                    "ok": True,
                    "logged_in": True,
                    "characters": characters,
                    "warning": str(exc)[:200],
                }
            )

        return jsonify({"ok": True, "logged_in": True, "characters": characters})

    @app.post("/api/3d/upload-character")
    @_login_required_api
    def api_3d_upload_character():
        uid = _session_user_id()
        f = request.files.get("file") or request.files.get("glb") or request.files.get("character")
        if not f or not getattr(f, "filename", None):
            return jsonify({"ok": False, "error": "Missing .glb file"}), 400

        filename = f.filename or "character.glb"
        if not filename.lower().endswith(".glb"):
            return jsonify({"ok": False, "error": "Only .glb files are allowed"}), 400

        data = f.read()
        if not data:
            return jsonify({"ok": False, "error": "Empty file"}), 400
        if len(data) > MAX_GLB_BYTES:
            return jsonify(
                {
                    "ok": False,
                    "error": f"File too large (max {MAX_GLB_BYTES // (1024 * 1024)}MB)",
                }
            ), 400

        display_name = (request.form.get("name") or "").strip()
        if not display_name:
            display_name = os.path.splitext(os.path.basename(filename))[0] or "Character"
        display_name = display_name[:120]

        safe = _safe_name(display_name)
        if not safe.lower().endswith(".glb"):
            object_name = f"{safe}.glb"
        else:
            object_name = safe
        path = f"{FOLDER}/{uid}/{uuid.uuid4().hex}_{object_name}"

        try:
            sb = _supabase()
            sb.storage.from_(BUCKET).upload(
                path,
                data,
                file_options={
                    "content-type": "model/gltf-binary",
                    "upsert": "true",
                },
            )
            url = _public_url(sb, path)
            ins = (
                sb.table("user_glb_characters")
                .insert({"user_id": uid, "name": display_name, "url": url})
                .execute()
            )
            row = (ins.data or [None])[0] or {}
            character = {
                "id": row.get("id"),
                "name": row.get("name") or display_name,
                "url": row.get("url") or url,
                "created_at": row.get("created_at"),
                "is_default": False,
            }
        except Exception as exc:
            return jsonify({"ok": False, "error": f"Upload failed: {str(exc)[:240]}" }), 500

        return jsonify({"ok": True, "character": character})

    return app
