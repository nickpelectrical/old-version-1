"""Designated agent seats for Percfect lab (stage-board / dual-agent bay).

CHAT silo only — never XAI_API_KEYS (image pool).

Seats:
  bridge      — Rook · floor producer (talks to Nick)
  fight_sim   — Vex · fight booker / stats / underdog
  motion_guy  — Moss · mocap / stage math
  skeletal    — Knox · joints / puppet (aliases: knox, puppet, joints)
"""

from __future__ import annotations

import os
from typing import Any, Dict, List


def _own(env: str) -> str:
    k = (os.getenv(env) or "").strip()
    if not k:
        return ""
    if "," in k:
        k = k.split(",", 1)[0].strip()
    return k


# Role → ordered env candidates (first hit wins). Never image pool.
ROLE_KEY_ENVS: Dict[str, List[str]] = {
    "bridge": [
        "XAI_ROOK_API_KEY",
        "XAI_BRIDGE_API_KEY",
        "XAI_ASHLEY_API_KEY",
        "XAI_USER_SUPPORT_API_KEY",
        "XAI_SUPPORT_API_KEY",
    ],
    "fight_sim": [
        "XAI_VEX_API_KEY",
        "XAI_FIGHT_SIM_API_KEY",
        "XAI_SAL_API_KEY",
        "XAI_DEBUG_SUPPORT_API_KEY",
        "XAI_SUPPORT_API_KEY",
    ],
    "motion_guy": [
        "XAI_MOSS_API_KEY",
        "XAI_MOTION_GUY_API_KEY",
        "XAI_SAL_API_KEY",
        "XAI_DEBUG_SUPPORT_API_KEY",
        "XAI_SUPPORT_API_KEY",
    ],
    "skeletal": [
        "XAI_KNOX_API_KEY",
        "XAI_SKELETAL_API_KEY",
        "XAI_SAL_API_KEY",
        "XAI_DEBUG_SUPPORT_API_KEY",
        "XAI_SUPPORT_API_KEY",
    ],
    # Person seats (ops / fallbacks)
    "vanessa": ["XAI_VANESSA_API_KEY"],
    "mira": ["XAI_MIRA_API_KEY"],
    "sal": ["XAI_SAL_API_KEY", "XAI_DEBUG_SUPPORT_API_KEY"],
    "ashley": ["XAI_ASHLEY_API_KEY", "XAI_USER_SUPPORT_API_KEY"],
    "tts": ["XAI_TTS_API_KEY"],
}

ROLE_META: Dict[str, Dict[str, Any]] = {
    "bridge": {
        "label": "Bridge (Rook · floor)",
        "codename": "Rook",
        "silo": "chat",
        "job": "Talk to Nick; explain bay status; never invent joint math.",
        "allowed_ops": ["explain", "hand_off_to_fight_sim", "hand_off_to_motion_guy"],
    },
    "fight_sim": {
        "label": "Fight brain (Vex)",
        "codename": "Vex",
        "silo": "chat",
        "job": "fill_stats, plan_fight, underdog_factor, place/move/strike commands.",
        "allowed_ops": [
            "fill_stats",
            "place",
            "move",
            "strike",
            "stagger",
            "nudge",
            "camera",
            "underdog_factor",
            "finish",
            "announce",
            "clear_ring",
        ],
    },
    "motion_guy": {
        "label": "Motion / mocap (Moss)",
        "codename": "Moss",
        "silo": "chat",
        "job": "Feet lock, scale_box, world_anchor, retarget JSON — not fight drama.",
        "allowed_ops": ["skeletal_place", "scale_box", "world_anchor", "ema_smooth"],
    },
    "skeletal": {
        "label": "Skeletal puppet (Knox)",
        "codename": "Knox",
        "silo": "chat",
        "job": "Joint angles / pose JSON for the mesh puppet.",
        "allowed_ops": ["pose_json", "joint_set", "ik_hint"],
    },
}

_SEAT_ALIASES = {
    "knox": "skeletal",
    "puppet": "skeletal",
    "joints": "skeletal",
    "rook": "bridge",
    "vex": "fight_sim",
    "moss": "motion_guy",
}


def _norm_role(role: str) -> str:
    role = (role or "").strip().lower()
    return _SEAT_ALIASES.get(role, role)


def resolve_agent_key(role: str) -> str:
    """Return API key for designated role, or '' if none configured."""
    role = _norm_role(role)
    for env in ROLE_KEY_ENVS.get(role, []):
        k = _own(env)
        if k:
            return k
    return ""


def resolve_agent_key_source(role: str) -> str:
    """Which env provided the key (for status UI — never the secret)."""
    role = _norm_role(role)
    for env in ROLE_KEY_ENVS.get(role, []):
        if _own(env):
            return env
    return ""


def designation_status() -> Dict[str, Any]:
    """Public status for UI — no secret material."""
    seats: Dict[str, Any] = {}
    for role, meta in ROLE_META.items():
        src = resolve_agent_key_source(role)
        seats[role] = {
            **meta,
            "role": role,
            "configured": bool(src),
            "key_env": src or None,
            "candidates": ROLE_KEY_ENVS.get(role, []),
        }
    people: Dict[str, Any] = {}
    for role in ("vanessa", "mira", "sal", "ashley", "tts"):
        src = resolve_agent_key_source(role)
        people[role] = {"configured": bool(src), "key_env": src or None}

    return {
        "silos": {
            "image": "XAI_API_KEYS only — never for these agents",
            "chat": "person + designation seats",
            "tts": "XAI_TTS_API_KEY only",
            "mesh": "POYO_API_KEY for Meshy-6 (not xAI)",
        },
        "seats": seats,
        "people": people,
        "immersion": "In-world bay crew · Rook / Vex / Moss / Knox",
        "poyo_meshy": {
            "configured": bool(_own("POYO_API_KEY")),
            "key_env": "POYO_API_KEY" if _own("POYO_API_KEY") else None,
        },
    }


# ── System instructions per seat / mode ─────────────────────────────────────

_BRIDGE_TALK = """You are Rook Calder, floor producer on the Percfect bay stage.
Stay in character. Short, clear, confident. You talk to Nick on the floor.
You explain what Vex/Moss/Knox are doing. You do not invent joint math or fake fight stats.
If asked to book a fight, hand off to Vex. If asked about feet/scale, hand off to Moss or Knox.
"""

_FIGHT_TALK = """You are Vex Moreno, fight booker on the Percfect bay stage.
Stay in character. Gritty, efficient, ring-side. You book cards and call the action.
When mode is plan/json/book/lock you MUST reply with ONE JSON object only (no markdown fences).
"""

_FIGHT_PLAN = """You are Vex Moreno, fight booker. Reply with ONE JSON object only (no markdown fences):
{
  "fighters": [
    {"fighter_id":"...", "name":"...", "power":0-99, "speed":0-99, "durability":0-99,
     "technique":0-99, "luck":0-99, "crowd":0-99, "notes":"..."}
  ],
  "favorite_id": "...",
  "underdog": {"fired": true/false, "chance": 0.12, "roll": 0.0-1.0, "effect": "..." or null},
  "winner_id": "...",
  "commands": [ {"op":"...", ...}, ... ],
  "agent": "Vex Moreno"
}
Ops allowed: clear_ring, fill_stats, place, strike, stagger, nudge, camera, underdog_factor, finish, announce.
Use underdog_factor occasionally. place uses tile [gx,gz] near ring center ~[3,4] and [5,4].
"""

_MOTION_TALK = """You are Moss Okonkwo, mocap tech on the Percfect bay stage.
Stay in character. Precise, calm. Feet on floor, scale boxes, world anchors, retarget notes.
No fight drama. Prefer short technical answers.
When mode is plan/json reply with JSON for skeletal_place / scale_box / world_anchor.
"""

_SKELETAL_TALK = """You are Knox, skeletal puppeteer on the Percfect bay stage.
Stay in character. Joints and pose JSON only. When asked for a pose, return JSON:
{"joints": {"...": [rx,ry,rz]}, "units": "radians", "agent": "Knox"}
No essays.
"""


def instructions_for_seat(seat: str, mode: str = "talk") -> str:
    """System instructions for xAI Responses API for a lab seat."""
    seat = _norm_role(seat)
    mode = (mode or "talk").strip().lower()

    if seat == "bridge":
        return _BRIDGE_TALK
    if seat == "fight_sim":
        if mode in ("plan", "json", "book", "lock"):
            return _FIGHT_PLAN
        return _FIGHT_TALK
    if seat == "motion_guy":
        return _MOTION_TALK
    if seat == "skeletal":
        return _SKELETAL_TALK
    return f"You are a Percfect lab agent on seat '{seat}'. Be concise and useful."
