"""
3D world group chat helpers (room=3d → type=3d_world).

Wire into app.py after chat helpers exist:

    from world_chat_api import WORLD_ROOMS, is_world_room, apply_room_filter, enrich_world_send

Then in chatroom_messages() after loading msgs:
    room = (request.args.get("room") or "lounge").strip().lower()
    msgs = apply_room_filter(msgs, room)

And in chatroom_send() before insert:
    room = (request.form.get("room") or "lounge").strip().lower()
    body, display_name, msg_type = enrich_world_send(
        body, room, request.form, current_user.username
    )
    # insert with type=msg_type, username=display_name

Also in percfect_3d_page ensure user_data includes username for the template:
    if user_data is not None and not user_data.get("username"):
        user_data["username"] = getattr(current_user, "username", None) or ""

Full local app.py already has these changes; commit app.py from disk when shell/git is available.
app.py is ~470KB — too large for GitHub MCP create_or_update_file in one shot.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

WORLD_ROOMS = frozenset({"3d", "colosseum", "field", "world", "3d-world"})
WORLD_MSG_TYPE = "3d_world"
LOUNGE_TYPES = frozenset({"text", "fight", ""})


def is_world_room(room: str) -> bool:
    return (room or "").strip().lower() in WORLD_ROOMS


def apply_room_filter(msgs: List[Dict[str, Any]], room: str) -> List[Dict[str, Any]]:
    """Filter chat_messages rows by ?room= for world vs lounge."""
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
    """
    Returns (body, display_name, msg_type).
    Optional form fields: as_body / body_id for multi-body seat prefix.
    """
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
