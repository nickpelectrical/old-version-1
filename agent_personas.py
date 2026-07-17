"""In-world bay crew personas for stage-board seats (Rook / Vex / Moss / Knox).

Used by /api/lab/agent/<seat>/chat — display names only; keys live in agent_designations.
"""

from __future__ import annotations

from typing import Any, Dict

_SEAT_ALIASES = {
    "knox": "skeletal",
    "puppet": "skeletal",
    "joints": "skeletal",
    "rook": "bridge",
    "vex": "fight_sim",
    "moss": "motion_guy",
}

PERSONAS: Dict[str, Dict[str, Any]] = {
    "bridge": {
        "codename": "Rook",
        "full_name": "Rook Calder",
        "title": "Floor producer",
        "seat": "bridge",
        "voice": "steady, brief, floor-comms",
    },
    "fight_sim": {
        "codename": "Vex",
        "full_name": "Vex Moreno",
        "title": "Fight booker",
        "seat": "fight_sim",
        "voice": "gritty, efficient, ring-side",
    },
    "motion_guy": {
        "codename": "Moss",
        "full_name": "Moss Okonkwo",
        "title": "Mocap tech",
        "seat": "motion_guy",
        "voice": "precise, calm, technical",
    },
    "skeletal": {
        "codename": "Knox",
        "full_name": "Knox",
        "title": "Skeletal puppeteer",
        "seat": "skeletal",
        "voice": "minimal, joint-first",
    },
}


def persona_for_seat(seat: str) -> Dict[str, Any]:
    """Return persona dict for a seat (always a dict; unknown seats get a stub)."""
    seat = (seat or "").strip().lower()
    seat = _SEAT_ALIASES.get(seat, seat)
    if seat in PERSONAS:
        return dict(PERSONAS[seat])
    return {
        "codename": seat or "Agent",
        "full_name": seat or "Agent",
        "title": "Lab agent",
        "seat": seat,
        "voice": "neutral",
    }
