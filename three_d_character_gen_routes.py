"""Route handlers for three_d_character_gen — imported by three_d_character_gen.init_app."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from flask import jsonify, request

import poyo_client
from poyo_client import PoyoError

# Late-bound from parent module to avoid circular import issues at load.
_m = None  # set by attach()


def attach(mod) -> None:
    global _m
    _m = mod


def register_routes(bp) -> None:
    """Register all /api/3d/* routes on the blueprint."""
    m = _m

    @bp.route("/api/3d/generate-character/config", methods=["GET"])
    def generate_character_config():
        return jsonify(
            {
                "ok": True,
                "configured": poyo_client.is_configured(),
                "mock": m._mock_enabled(),
                "model": poyo_client.POYO_MODEL_MESHY_6,
                "views": list(m.VIEW_SLOTS),
                "max_images": 4,
                "front_required": True,
                "cost_credits_hint": 60,
                "rigging_default": True,
                "library_character_views": True,
                "message": (
                    None
                    if poyo_client.is_configured() or m._mock_enabled()
                    else "POYO_API_KEY is not set — 3D generation unavailable until the key is added on Render."
                ),
            }
        )

    @bp.route("/api/3d/library-characters", methods=["GET"])
    def list_library_characters_for_3d():
        user_id, err = m._require_login()
        if err:
            return err
        # Prefer flask-login numeric id; fall back to session user_id.
        uid = None
        try:
            from flask_login import current_user  # type: ignore
            if getattr(current_user, "is_authenticated", False):
                uid = current_user.id
        except Exception:
            uid = None
        if uid is None and user_id is not None:
            try:
                uid = int(str(user_id).strip()) if str(user_id).strip().isdigit() else user_id
            except (TypeError, ValueError):
                uid = user_id
        if uid is None:
            return jsonify(error="Log in required", login_required=True), 401
        try:
            import app as app_mod
            res = (
                app_mod.supabase.table("characters")
                .select("id,name,primary_image_url,images,spin_video_url,created_at")
                .eq("user_id", uid)
                .order("created_at", desc=True)
                .limit(50)
                .execute()
            )
            rows = res.data or []
        except Exception as e:
            return jsonify(error=f"Could not list characters: {e}", characters=[]), 500

        out = []
        for r in rows:
            imgs = r.get("images") or []
            if not isinstance(imgs, list):
                imgs = []
            img_urls = [u.strip() for u in imgs if isinstance(u, str) and u.strip()]
            n_views = len(img_urls)
            if n_views < 1 and r.get("primary_image_url"):
                n_views = 1
                if not img_urls:
                    img_urls = [str(r.get("primary_image_url")).strip()]
            out.append(
                {
                    "id": r.get("id"),
                    "name": r.get("name") or "Character",
                    "primary_image_url": r.get("primary_image_url"),
                    "images": img_urls[:4],
                    "view_count": n_views,
                    "has_spin": bool(r.get("spin_video_url")),
                    "ready_for_3d": n_views >= 4,
                }
            )
        return jsonify({"ok": True, "characters": out, "count": len(out)})

    @bp.route("/api/3d/generate-character", methods=["POST"])
    def generate_character():
        user_id, err = m._require_login()
        if err:
            return err

        mock = m._mock_enabled()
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

        name = "Character"
        options: Dict[str, Any] = {"rig": True}
        library_char_id = None

        if request.content_type and "multipart/form-data" in (request.content_type or ""):
            name = (request.form.get("name") or name).strip() or name
            library_char_id = (
                request.form.get("character_id") or request.form.get("char_id") or ""
            ).strip() or None
            rig_raw = request.form.get("rig", request.form.get("enable_rigging", "true"))
            options["rig"] = str(rig_raw).lower() not in ("0", "false", "no", "off")
            h_raw = request.form.get("rigging_height_meters") or request.form.get("height_meters")
            if h_raw not in (None, ""):
                options["rigging_height_meters"] = h_raw
            if request.form.get("topology"):
                options["topology"] = request.form.get("topology")
            if request.form.get("target_polycount") is not None:
                options["target_polycount"] = request.form.get("target_polycount")
        else:
            body = request.get_json(silent=True) or {}
            name = str(body.get("name") or name).strip() or name
            raw_cid = body.get("character_id") or body.get("char_id")
            if raw_cid is not None and str(raw_cid).strip() != "":
                library_char_id = raw_cid
            if "rig" in body or "enable_rigging" in body or "rigging" in body:
                options["rig"] = bool(
                    body.get("rig", body.get("enable_rigging", body.get("rigging", True)))
                )
            else:
                options["rig"] = True
            if body.get("rigging_height_meters") is not None or body.get("height_meters") is not None:
                options["rigging_height_meters"] = body.get(
                    "rigging_height_meters", body.get("height_meters")
                )
            if body.get("topology"):
                options["topology"] = body["topology"]
            if body.get("target_polycount") is not None:
                options["target_polycount"] = body["target_polycount"]

        if library_char_id is not None and (not name or name in ("Character", "Meshy Character")):
            _lib_map, lib_name, _ = m._views_from_library_character(user_id, library_char_id)
            if lib_name:
                name = lib_name

        ordered_urls, slot_map, collect_err = m._collect_view_urls(user_id)
        if collect_err:
            return jsonify(error=collect_err), 400

        if not ordered_urls and not mock:
            return jsonify(
                error=(
                    "Pick a Characters library card (uses its 4 views automatically), "
                    "or open Manual views and provide at least a Front photo."
                )
            ), 400

        if mock:
            job = m._start_mock_job(user_id, name, {**options, "views": list(slot_map.keys())})
            return jsonify(
                {
                    "ok": True,
                    "async": True,
                    "job_id": job["id"],
                    "status": job["status"],
                    "mock": True,
                    "message": job.get("message"),
                    "views": list(slot_map.keys()) or ["front"],
                }
            ), 202

        abs_urls: List[str] = []
        try:
            for u in ordered_urls:
                abs_u = m._absolutize_image_url(u)
                if not (abs_u.startswith("https://") or abs_u.startswith("http://")):
                    return jsonify(error=f"image_url must be a public http(s) URL: {u[:64]}"), 400
                abs_urls.append(abs_u)
        except ValueError as e:
            return jsonify(error=str(e)), 400

        if not abs_urls:
            return jsonify(error="No usable image URLs after rehost."), 400

        meshy_opts: Dict[str, Any] = {
            "enable_rigging": bool(options.get("rig", True)),
            "enable_texture": True,
            "enable_pbr": True,
            "enable_animation": bool(options.get("animation", options.get("enable_animation", True))),
        }
        if options.get("topology"):
            meshy_opts["topology"] = options["topology"]
        if options.get("target_polycount") is not None:
            meshy_opts["target_polycount"] = options["target_polycount"]
        if options.get("rigging_height_meters") is not None:
            meshy_opts["rigging_height_meters"] = options["rigging_height_meters"]

        ordered_abs: List[str] = []
        named: Dict[str, str] = {}
        for slot in m.VIEW_SLOTS:
            if slot not in slot_map:
                continue
            try:
                au = m._absolutize_image_url(slot_map[slot])
            except ValueError as e:
                return jsonify(error=str(e)), 400
            ordered_abs.append(au)
            named[f"{slot}_image_url"] = au
        abs_urls = ordered_abs or abs_urls
        meshy_opts.update(named)

        try:
            created = poyo_client.create_meshy_task(image_urls=abs_urls, options=meshy_opts)
            poyo_task_id = poyo_client._task_id_from_create(created)
        except PoyoError as e:
            return jsonify(error=str(e), configured=True), 502
        except Exception as e:
            return jsonify(error=f"PoYo create failed: {e}"), 502

        import uuid as _uuid
        job_id = _uuid.uuid4().hex[:16]
        job = {
            "id": job_id,
            "user_id": user_id,
            "status": "processing",
            "created_at": m._utc_now(),
            "updated_at": m._utc_now(),
            "name": name,
            "options": meshy_opts,
            "image_urls": abs_urls,
            "views": [s for s in m.VIEW_SLOTS if s in slot_map],
            "mock": False,
            "poyo_task_id": poyo_task_id,
            "message": (
                f"PoYo Meshy-6 multi-image task created ({len(abs_urls)} view"
                f"{'s' if len(abs_urls) != 1 else ''}) — generating (often several minutes)…"
            ),
        }

        inline = poyo_client._output_glb_url(created)
        st = poyo_client._status_of(created)
        if inline and st in {"succeeded", "success", "completed", "complete", "done", "finished"}:
            try:
                entry = m.store_user_glb_character(
                    user_id,
                    glb_url=inline,
                    name=name,
                    source="meshy-6-multi",
                    poyo_task_id=poyo_task_id,
                    extra={"remote_glb_url": inline, "views": job["views"]},
                )
                job["status"] = "done"
                job["character"] = entry
                job["glb_url"] = entry["glb_url"]
                job["message"] = "3D character ready"
            except Exception as e:
                # CDN fallback for inline completion store failure
                entry = {
                    "id": _uuid.uuid4().hex[:12],
                    "name": name,
                    "glb_url": inline,
                    "source": "meshy-6-multi-remote",
                    "created_at": m._utc_now(),
                    "user_id": user_id,
                    "poyo_task_id": poyo_task_id,
                    "note": f"remote CDN (local store failed: {e})",
                    "extra": {"remote_glb_url": inline},
                }
                job["status"] = "done"
                job["character"] = entry
                job["glb_url"] = inline
                job["remote_glb_url"] = inline
                job["store_warning"] = str(e)
                job["message"] = "3D character ready (CDN URL — rehost failed, dock now)"

        m._save_job(job)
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
                "remote_glb_url": job.get("remote_glb_url"),
                "views": job.get("views"),
                "image_count": len(abs_urls),
            }
        ), code

    @bp.route("/api/3d/generate-character/<job_id>", methods=["GET"])
    def generate_character_status(job_id: str):
        user_id, err = m._require_login()
        if err:
            return err

        job = m._load_job(job_id)
        if not job:
            return jsonify(error="Job not found", status="error"), 404

        if str(job.get("user_id")) != str(user_id) and not m._is_admin(user_id):
            return jsonify(error="Job not found", status="error"), 404

        if job.get("mock"):
            job = m._advance_mock_job(job)
        elif job.get("status") not in ("done", "failed"):
            job = m._poll_live_job(job)

        return jsonify(
            {
                "ok": job.get("status") == "done",
                "job_id": job.get("id"),
                "status": job.get("status"),
                "message": job.get("message"),
                "error": job.get("error"),
                "mock": bool(job.get("mock")),
                "character": job.get("character"),
                "glb_url": job.get("glb_url"),
                "remote_glb_url": job.get("remote_glb_url"),
                "store_warning": job.get("store_warning"),
                "poyo_task_id": job.get("poyo_task_id"),
                "updated_at": job.get("updated_at"),
                "views": job.get("views"),
            }
        )

    @bp.route("/api/3d/characters", methods=["GET"])
    def list_characters():
        user_id, err = m._require_login()
        if err:
            return err
        chars = m.list_user_characters(user_id)
        return jsonify({"ok": True, "characters": chars, "count": len(chars)})

    @bp.route("/api/3d/upload-character", methods=["POST"])
    def upload_character():
        user_id, err = m._require_login()
        if err:
            return err

        name = "Uploaded Character"
        glb_bytes = None

        if request.content_type and "multipart/form-data" in (request.content_type or ""):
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
                entry = m.store_user_glb_character(
                    user_id, glb_url=url, name=name, source="upload"
                )
                return jsonify({"ok": True, "character": entry})
            except Exception as e:
                return jsonify(error=str(e)), 400

        try:
            entry = m.store_user_glb_character(
                user_id, glb_bytes=glb_bytes, name=name, source="upload"
            )
        except Exception as e:
            return jsonify(error=str(e)), 400
        return jsonify({"ok": True, "character": entry})
