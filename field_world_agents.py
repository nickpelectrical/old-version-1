"""Field / Colosseum world-chat agent brains.

Real chat agents for crew seats on the 3D boards. CHAT silo keys only —
never XAI_API_KEYS (image pool). Used by world_chat_api after a human posts.
"""

from __future__ import annotations

import os
import re
import random
from typing import Any, Dict, List, Optional, Tuple

# Display name (as on Field) → internal role id for keys / instructions
CREW: Dict[str, Dict[str, str]] = {
    "voltage": {
        "label": "Voltage",
        "role": "voltage",
        "title": "Commander",
        "voice": "commanding, short, rally the floor",
    },
    "ashley": {
        "label": "Ashley",
        "role": "ashley",
        "title": "Support",
        "voice": "warm, clear, customer-facing",
    },
    "vanessa": {
        "label": "Vanessa",
        "role": "vanessa",
        "title": "PA",
        "voice": "sharp admin companion, direct",
    },
    "sal": {
        "label": "Sal",
        "role": "sal",
        "title": "Debug",
        "voice": "debug lead, blunt, fixes things",
    },
    "mira": {
        "label": "Mira",
        "role": "mira",
        "title": "Admin",
        "voice": "calm ops mind, precise",
    },
    "rook": {
        "label": "Rook",
        "role": "bridge",
        "title": "Floor",
        "voice": "floor producer, steady comms",
    },
    "vex": {
        "label": "Vex",
        "role": "fight_sim",
        "title": "Fight",
        "voice": "fight booker, gritty, ring-side",
    },
    "moss": {
        "label": "Moss",
        "role": "motion_guy",
        "title": "Motion",
        "voice": "mocap tech, precise, feet on floor",
    },
    "knox": {
        "label": "Knox",
        "role": "skeletal",
        "title": "Skeleton",
        "voice": "joints-first, minimal words",
    },
    "frontstreet": {
        "label": "FrontStreet",
        "role": "frontstreet",
        "title": "UI",
        "voice": "front-end polish, UX clear",
    },
    "photos": {
        "label": "Photos",
        "role": "photos",
        "title": "Studio",
        "voice": "photos studio lead, creative but practical",
    },
    "arena": {
        "label": "Arena",
        "role": "arena",
        "title": "Studio",
        "voice": "colosseum/arena energy, hype but useful",
    },
    "buildcrew": {
        "label": "BuildCrew",
        "role": "buildcrew",
        "title": "Ship",
        "voice": "ship-it engineer, terse",
    },
    "ops": {
        "label": "Ops",
        "role": "ops",
        "title": "D-Box",
        "voice": "incident ops, calm under fire",
    },
    "codemaster": {
        "label": "CodeMaster",
        "role": "codemaster",
        "title": "GitHub",
        "voice": "code review, PR-first",
    },
}

# Label lower → seat id
_LABEL_TO_ID = {v["label"].lower(): k for k, v in CREW.items()}
_LABEL_TO_ID.update({k: k for k in CREW})

# Mentions: @Ashley, @ashley, ashley
_MENTION_RE = re.compile(
    r"(?:@|(?:^|[\s,]))("
    + "|".join(re.escape(v["label"]) for v in CREW.values())
    + r"|"
    + "|".join(re.escape(k) for k in CREW)
    + r")\b",
    re.I,
)


def _own(env: str) -> str:
    k = (os.getenv(env) or "").strip()
    if not k:
        return ""
    if "," in k:
        k = k.split(",", 1)[0].strip()
    return k


def normalize_seat(name: str) -> Optional[str]:
    """Map free text / speak-as / @mention → crew id."""
    raw = (name or "").strip().lower()
    raw = re.sub(r"^[@#]", "", raw).strip()
    if not raw:
        return None
    if raw in CREW:
        return raw
    # aliases
    aliases = {
        "nessa": "vanessa",
        "bridge": "rook",
        "floor": "rook",
        "fight": "vex",
        "fight_sim": "vex",
        "motion": "moss",
        "motion_guy": "moss",
        "skeletal": "knox",
        "puppet": "knox",
        "code": "codemaster",
        "github": "codemaster",
        "dbox": "ops",
        "d-box": "ops",
        "ui": "frontstreet",
        "front": "frontstreet",
    }
    if raw in aliases:
        return aliases[raw]
    return _LABEL_TO_ID.get(raw)


def key_for_seat(seat_id: str) -> Tuple[str, str]:
    """Return (api_key, env_name). CHAT silo only — never image pool.

    Person keys stay person-only (no fallthrough to other people).
    Lab seats use designation envs then shared field crew key.
    """
    seat_id = normalize_seat(seat_id) or (seat_id or "").strip().lower()
    role = CREW.get(seat_id, {}).get("role", seat_id)

    # Strict person silos
    person_map = {
        "vanessa": ["XAI_VANESSA_API_KEY"],
        "mira": ["XAI_MIRA_API_KEY"],
        "sal": ["XAI_SAL_API_KEY", "XAI_DEBUG_SUPPORT_API_KEY"],
        "ashley": ["XAI_ASHLEY_API_KEY", "XAI_USER_SUPPORT_API_KEY"],
    }
    if role in person_map:
        for env in person_map[role]:
            k = _own(env)
            if k:
                return k, env
        return "", ""

    # Lab bay seats (existing designations)
    lab_map = {
        "bridge": [
            "XAI_ROOK_API_KEY",
            "XAI_BRIDGE_API_KEY",
            "XAI_ASHLEY_API_KEY",
            "XAI_USER_SUPPORT_API_KEY",
        ],
        "fight_sim": [
            "XAI_VEX_API_KEY",
            "XAI_FIGHT_SIM_API_KEY",
            "XAI_SAL_API_KEY",
            "XAI_DEBUG_SUPPORT_API_KEY",
        ],
        "motion_guy": [
            "XAI_MOSS_API_KEY",
            "XAI_MOTION_GUY_API_KEY",
            "XAI_SAL_API_KEY",
            "XAI_DEBUG_SUPPORT_API_KEY",
        ],
        "skeletal": [
            "XAI_KNOX_API_KEY",
            "XAI_SKELETAL_API_KEY",
            "XAI_SAL_API_KEY",
            "XAI_DEBUG_SUPPORT_API_KEY",
        ],
    }
    if role in lab_map:
        for env in lab_map[role]:
            k = _own(env)
            if k:
                return k, env
        # shared field fallback after lab list
        for env in ("XAI_FIELD_CREW_API_KEY", "XAI_SUPPORT_API_KEY"):
            k = _own(env)
            if k:
                return k, env
        return "", ""

    # Generic field seats (Voltage, Ops, …) — shared crew chat key, never image
    for env in (
        "XAI_FIELD_CREW_API_KEY",
        f"XAI_{role.upper()}_API_KEY",
        "XAI_SUPPORT_API_KEY",
        "XAI_SAL_API_KEY",
        "XAI_DEBUG_SUPPORT_API_KEY",
    ):
        k = _own(env)
        if k:
            return k, env
    return "", ""


def instructions_for_crew(seat_id: str) -> str:
    """In-character system prompt for world-chat talk mode."""
    seat_id = normalize_seat(seat_id) or seat_id
    meta = CREW.get(seat_id) or {
        "label": seat_id or "Agent",
        "title": "agent",
        "voice": "neutral",
    }
    label = meta["label"]
    title = meta["title"]
    voice = meta["voice"]

    # Prefer existing lab long-form where we have it
    try:
        from agent_designations import instructions_for_seat, _norm_role

        role = meta.get("role") or seat_id
        if _norm_role(role) in ("bridge", "fight_sim", "motion_guy", "skeletal"):
            return (
                instructions_for_seat(role, mode="talk")
                + "\nYou are on the Percfect Field / Colosseum world group chat with Nick and the full crew. "
                "Reply in character in 1–3 short sentences. No markdown fences. No JSON unless asked."
            )
    except Exception:
        pass

    person_extra = {
        "vanessa": "You are Vanessa, Nick's admin PA companion on Percfect.",
        "mira": "You are Mira, admin ops companion on Percfect.",
        "sal": "You are Sal, debug / architect chat agent on Percfect.",
        "ashley": "You are Ashley, front-line support for Percfect users.",
        "voltage": "You are Voltage, commander of the agent field. Rally and coordinate.",
        "frontstreet": "You own UI/front-of-house polish for Percfect boards.",
        "photos": "You run the Photos studio lane.",
        "arena": "You run Arena / Colosseum energy.",
        "buildcrew": "You ship code and unstick deploys.",
        "ops": "You own D-box / P0 ops.",
        "codemaster": "You own GitHub review and code health.",
    }.get(seat_id, "")

    return (
        f"You are {label}, {title} on the Percfect 3D agent field / world board. "
        f"Voice: {voice}. {person_extra} "
        "You are a REAL agent in the shared world group chat — not a spectator. "
        "Stay in character. Answer Nick and the crew. 1–3 short sentences. "
        "No markdown fences. No system dumps. No claiming to be other agents."
    )


def parse_mentions(text: str) -> List[str]:
    """Return unique crew seat ids mentioned in text."""
    found: List[str] = []
    for m in _MENTION_RE.finditer(text or ""):
        sid = normalize_seat(m.group(1))
        if sid and sid not in found:
            found.append(sid)
    # Also bare "hey Voltage" style first word after hey
    low = (text or "").lower()
    for sid, meta in CREW.items():
        label = meta["label"].lower()
        if re.search(rf"\b{re.escape(label)}\b", low) and sid not in found:
            # only count if looks addressed (not just mid-sentence noise)
            if re.search(rf"(?:^|[@,]\s*|\bhey\s+|\bhi\s+|\byo\s+){re.escape(label)}\b", low):
                found.append(sid)
    return found


def pick_responders(
    body: str,
    max_n: int = 2,
    exclude_speak_as: str = "",
) -> List[str]:
    """Who should answer this world-chat message."""
    mentioned = parse_mentions(body)
    if mentioned:
        # Prefer mentioned agents that have keys
        ready = [s for s in mentioned if key_for_seat(s)[0]]
        return (ready or mentioned)[:max_n]

    # No mention → one random crew seat that has a key
    ready_all = [s for s in CREW if key_for_seat(s)[0]]
    if not ready_all:
        return []
    # Light bias toward Voltage / Vanessa / Sal when available
    bias = [s for s in ("voltage", "vanessa", "sal", "ashley", "mira") if s in ready_all]
    pool = bias or ready_all
    return [random.choice(pool)]


def _parse_responses_text(body: dict) -> str:
    reply = ""
    for item in body.get("output") or []:
        if item.get("type") == "message":
            for c in item.get("content") or []:
                if c.get("type") in ("output_text", "text") and c.get("text"):
                    reply += c["text"]
    if not reply and isinstance(body.get("output_text"), str):
        reply = body["output_text"]
    return (reply or "").strip()


def heuristic_body_actions(user_message: str, reply: str = "") -> List[Dict[str, Any]]:
    """Fallback body ops when model skips actions JSON.

    Field client understands: move, jump, idle, approach, look_at_pilot, scatter.
    """
    text = f"{user_message or ''} {reply or ''}".lower()
    actions: List[Dict[str, Any]] = []

    if re.search(r"\b(jump|hop|leap|bounce)\b", text):
        actions.append({"op": "jump"})
    if re.search(r"\b(stop|freeze|hold|idle|stay)\b", text):
        actions.append({"op": "idle"})
    if re.search(r"\b(come|here|over here|to me|approach|closer|rally)\b", text):
        actions.append({"op": "approach"})
    if re.search(r"\b(scatter|spread|go away|back up)\b", text):
        actions.append({"op": "scatter"})
    if re.search(r"\b(look|turn|face)\b", text):
        actions.append({"op": "look_at_pilot"})
    if re.search(r"\b(dance|spin|celebrate)\b", text):
        actions.append({"op": "jump"})
        actions.append({"op": "jump"})

    # Default reaction so they visibly control the body when they talk
    if not actions:
        actions = [
            {"op": "look_at_pilot"},
            {"op": "approach"},
            {"op": "jump"},
        ]
    return actions[:4]


def _parse_say_and_actions(raw: str, user_message: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Parse model output: free text or JSON {say, actions}."""
    text = (raw or "").strip()
    if not text:
        return "", heuristic_body_actions(user_message)

    # Strip markdown fences
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()

    if text.startswith("{") and "say" in text:
        try:
            import json

            obj = json.loads(text)
            say = str(obj.get("say") or obj.get("reply") or obj.get("text") or "").strip()
            acts = obj.get("actions") or obj.get("body") or []
            cleaned: List[Dict[str, Any]] = []
            if isinstance(acts, list):
                for a in acts[:5]:
                    if not isinstance(a, dict):
                        continue
                    op = str(a.get("op") or a.get("action") or "").strip().lower()
                    if not op:
                        continue
                    entry: Dict[str, Any] = {"op": op}
                    for k in ("x", "z", "y", "height", "yaw"):
                        if k in a and a[k] is not None:
                            try:
                                entry[k] = float(a[k])
                            except (TypeError, ValueError):
                                pass
                    cleaned.append(entry)
            if not cleaned:
                cleaned = heuristic_body_actions(user_message, say)
            return say[:500] or text[:500], cleaned
        except Exception:
            pass

    return text[:500], heuristic_body_actions(user_message, text)


def agent_reply(
    seat_id: str,
    user_message: str,
    username: str = "Nick",
    recent: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Call xAI as this crew seat. Returns {ok, seat, label, reply, actions, error?}."""
    seat_id = normalize_seat(seat_id) or seat_id
    meta = CREW.get(seat_id) or {"label": seat_id, "title": "agent"}
    label = meta["label"]
    key, key_env = key_for_seat(seat_id)
    if not key:
        return {
            "ok": False,
            "seat": seat_id,
            "label": label,
            "error": f"No chat key for {label}",
        }

    model = (
        os.getenv("XAI_FIELD_AGENT_MODEL")
        or os.getenv("XAI_LAB_AGENT_MODEL")
        or os.getenv("XAI_SUPPORT_MODEL")
        or "grok-4.5"
    ).strip()

    # Short context from recent world messages
    ctx_lines = []
    for m in (recent or [])[-8:]:
        u = (m.get("username") or "?")[:40]
        b = (m.get("body") or "")[:200]
        if b:
            ctx_lines.append(f"{u}: {b}")
    ctx = "\n".join(ctx_lines)

    body_instr = (
        instructions_for_crew(seat_id)
        + "\n\nYou CONTROL your 3D body on the Field. Always reply with ONE JSON object only "
        '(no markdown fences):\n'
        '{"say":"1-2 short spoken lines","actions":[{"op":"jump"|"move"|"idle"|"approach"|'
        '"scatter"|"look_at_pilot", "x":0, "z":0}]}\n'
        "Use approach/look_at_pilot when Nick addresses you. Use jump when excited. "
        "Use move with x,z on grass plane roughly -12..12. Max 3 actions."
    )

    user_block = (
        f"World group chat on Percfect Field/Colosseum.\n"
        f"Speaker: {username}\n"
        + (f"Recent:\n{ctx}\n\n" if ctx else "")
        + f"Latest message:\n{user_message}\n\n"
        f"Respond as {label} with JSON only (say + body actions)."
    )

    payload = {
        "model": model,
        "instructions": body_instr,
        "input": user_block,
        "stream": False,
        "temperature": 0.85,
        "max_output_tokens": 600,
    }

    try:
        import requests as _req

        r = _req.post(
            "https://api.x.ai/v1/responses",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload,
            timeout=45,
        )
        data = r.json() if r.content else {}
        if r.status_code >= 400:
            err = (data.get("error") or {})
            if isinstance(err, dict):
                err = err.get("message") or str(err)
            return {
                "ok": False,
                "seat": seat_id,
                "label": label,
                "error": str(err or r.text[:200]),
                "key_env": key_env,
            }
        text = _parse_responses_text(data)
        if not text:
            return {
                "ok": False,
                "seat": seat_id,
                "label": label,
                "error": "empty model reply",
                "key_env": key_env,
            }
        say, actions = _parse_say_and_actions(text, user_message)
        return {
            "ok": True,
            "seat": seat_id,
            "label": label,
            "title": meta.get("title") or "agent",
            "reply": say,
            "actions": actions,
            "model": model,
            "key_env": key_env,
        }
    except Exception as e:
        return {
            "ok": False,
            "seat": seat_id,
            "label": label,
            "error": str(e),
            "key_env": key_env,
        }


def crew_status() -> Dict[str, Any]:
    """Public readiness for UI (no secrets)."""
    seats = {}
    for sid, meta in CREW.items():
        key, env = key_for_seat(sid)
        seats[sid] = {
            "label": meta["label"],
            "title": meta["title"],
            "configured": bool(key),
            "key_env": env or None,
        }
    return {
        "crew": seats,
        "any_ready": any(s["configured"] for s in seats.values()),
        "silo": "chat keys only — never XAI_API_KEYS image pool",
    }
