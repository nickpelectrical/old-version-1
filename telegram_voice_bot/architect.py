"""Call xAI multi-agent (Admin Architect) via /v1/responses."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple

import httpx

from . import config

INSTRUCTIONS = """You work directly for the PercfectAI site admin (private Telegram).
You are an expert full-stack developer for percfectai.com (Flask, Jinja, JS, Render, Vercel, Supabase, xAI).
You know AI character product patterns (Character.AI, Viggle-class apps) and help Percfect stay unique.

When the admin wants code written by Grok Build:
- End actionable plans with a clear ### BUILD_TASK section (goal, files, steps, done when).
- Keep replies useful when spoken aloud: short paragraphs, then details.

Never invent API keys or passwords. Be direct.
"""


def _extract_text(data: dict) -> str:
    texts: List[str] = []
    for item in data.get("output") or []:
        if not isinstance(item, dict):
            continue
        for c in item.get("content") or []:
            if isinstance(c, dict) and c.get("text"):
                texts.append(str(c["text"]))
    if data.get("output_text"):
        texts.append(str(data["output_text"]))
    return "\n".join(t for t in texts if t).strip()


def chat(message: str, history: List[Dict[str, str]] | None = None) -> Tuple[str, Dict[str, Any]]:
    key = config.xai_key()
    if not key:
        raise RuntimeError("No XAI key set (XAI_DEBUG_SUPPORT_API_KEY or XAI_FULL_API_KEY).")

    parts = []
    for turn in (history or [])[-16:]:
        role = turn.get("role")
        content = (turn.get("content") or "").strip()
        if not content:
            continue
        if role == "user":
            parts.append(f"User: {content}")
        elif role == "assistant":
            parts.append(f"Assistant: {content}")
    parts.append(message)
    input_text = "\n\n".join(parts)

    model = config.multiagent_model()
    try:
        max_out = int(config.env("XAI_ADMIN_MULTIAGENT_MAX_OUTPUT") or "16000")
    except ValueError:
        max_out = 16000
    try:
        temperature = float(config.env("TELEGRAM_ARCHITECT_TEMPERATURE") or "1.0")
    except ValueError:
        temperature = 1.0

    payload = {
        "model": model,
        "instructions": config.env("XAI_ADMIN_MULTIAGENT_INSTRUCTIONS") or INSTRUCTIONS,
        "max_output_tokens": max(512, min(max_out, 100000)),
        "temperature": max(0.0, min(temperature, 2.0)),
        "tools": [{"type": "web_search"}],
        "stream": False,
        "input": input_text,
    }

    with httpx.Client(timeout=180.0) as client:
        r = client.post(
            "https://api.x.ai/v1/responses",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        if r.status_code >= 400:
            # retry without tools
            payload.pop("tools", None)
            r = client.post(
                "https://api.x.ai/v1/responses",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
        if r.status_code >= 400:
            raise RuntimeError(f"xAI error {r.status_code}: {r.text[:400]}")
        data = r.json()

    text = _extract_text(data)
    if not text:
        raise RuntimeError("Empty multi-agent reply.")
    return text, {"model": model, "raw_id": data.get("id")}
