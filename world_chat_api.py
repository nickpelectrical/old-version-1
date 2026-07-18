"""
3D multi-body world group chat API.

Routes (no app.py edit required if init_app wires this):
  GET  /api/3d/world-chat/messages?after=
  POST /api/3d/world-chat/send   form: body, as_body?

Also helpers for optional Lounge integration (room=3d on chatroom_*).
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from flask import Blueprint, jsonify, request

WORLD_ROOMS = frozenset({"3d", "colosseum", "field", "world", "3d-world"})
WORLD_MSG_TYPE = "3d_world"
LOUNGE_TYPES = frozenset({"text", "fight", ""})

bp = Blueprint("world_chat_api", __name__)


def is_world_room(room: str) -> bool:
    return (room or "").strip().lower() in WORLD_ROOMS


def apply_room_filter(msgs: List[Dict[str, Any]], room: str) -> List[Dict[str, Any]]:
    room = (room or "lounge").strip().lower()
    if is_world_room(room):
        return [m for m in msgs if str(m.get("type") or "") == WORLD_MSG_TYPE]
    return [m for m in msgs if str(m.get("type") or "text") in LOUNGE_TYPES]


def enrich_world_send(
    body: str,
    room: str,
    form: Any,
    username: str,
) -> Tuple[str, str, str]:
    room = (room or "lounge").strip().lower()
    msg_type = WORLD_MSG_TYPE if is_world_room(room) else "text"
    display_name = username or "anon"
    as_body = ""
    try:
        as_body = (form.get("as_body") or form.get("body_id") or "").strip()[:32]
    except Exception:
        as_body = ""
    as_body = re.sub(r"[^a-zA-Z0-9 _\-]", "", as_body).strip()
    if as_body and msg_type == WORLD_MSG_TYPE:
        body = f"[{as_body}] {body}"[:500]
        display_name = f"{as_body} · {username}"[:80]
    return body, display_name, msg_type


def _app_bits():
    """Pull supabase + auth helpers from main app module."""
    import app as app_mod

    return app_mod


@bp.route("/api/3d/world-chat/messages", methods=["GET"])
def world_chat_messages():
    """Poll 3D world feed only (type=3d_world). Public read."""
    try:
        app_mod = _app_bits()
        res = (
            app_mod.supabase.table("chat_messages")
            .select("id,username,body,type,media_url,created_at")
            .eq("hidden", False)
            .eq("type", WORLD_MSG_TYPE)
            .order("id", desc=True)
            .limit(60)
            .execute()
        )
        msgs = list(reversed(res.data or []))
        after = request.args.get("after")
        if after:
            try:
                aid = int(after)
                msgs = [m for m in msgs if m["id"] > aid]
            except ValueError:
                pass
        return jsonify(msgs)
    except Exception:
        # Fallback: filter client-side from last 80 of any messages (old deploy)
        try:
            app_mod = _app_bits()
            res = (
                app_mod.supabase.table("chat_messages")
                .select("id,username,body,type,media_url,created_at")
                .eq("hidden", False)
                .order("id", desc=True)
                .limit(80)
                .execute()
            )
            msgs = apply_room_filter(list(reversed(res.data or [])), "3d")
            after = request.args.get("after")
            if after:
                try:
                    aid = int(after)
                    msgs = [m for m in msgs if m["id"] > aid]
                except ValueError:
                    pass
            return jsonify(msgs)
        except Exception:
            return jsonify([])


@bp.route("/api/3d/world-chat/send", methods=["POST"])
def world_chat_send():
    """Send to 3D world feed. Login required."""
    app_mod = _app_bits()
    try:
        from flask_login import current_user, login_required  # noqa: F401
    except Exception:
        pass
    try:
        from flask_login import current_user
        if not getattr(current_user, "is_authenticated", False):
            return jsonify(error="Log in to chat on the 3D board.", login_required=True), 401
    except Exception:
        return jsonify(error="Log in to chat on the 3D board.", login_required=True), 401

    body, err = app_mod._chat_clean(request.form.get("body", "") or (request.get_json(silent=True) or {}).get("body", ""))
    if err:
        return jsonify({"error": err}), 400
    if not getattr(current_user, "is_admin", False) and app_mod._chat_rate_limited(current_user.id):
        return jsonify({"error": "You're sending messages too fast — slow down a moment."}), 429

    body, display_name, msg_type = enrich_world_send(
        body, "3d", request.form or (request.get_json(silent=True) or {}), current_user.username
    )
    try:
        row = app_mod.supabase.table("chat_messages").insert({
            "user_id": current_user.id,
            "username": display_name,
            "body": body,
            "type": msg_type,
        }).execute()
        return jsonify((row.data or [None])[0] or {"ok": True, "body": body, "username": display_name})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def init_app(app) -> None:
    """Register world-chat blueprint (idempotent) + PoYo CDN proxy for stage GLBs."""
    name = bp.name
    if name not in getattr(app, "blueprints", {}):
        app.register_blueprint(bp)

    # PoYo CDN GLB proxy for Colosseum recovered bodies (safe if already on app.py)
    try:
        import poyo_cdn_proxy
        poyo_cdn_proxy.init_app(app)
    except Exception:
        pass
