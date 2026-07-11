"""Queue tasks to percfectai.com Grok Build bridge."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import httpx

from . import config


def _headers() -> Dict[str, str]:
    token = config.env("GROK_BUILD_BRIDGE_TOKEN") or config.env("BRIDGE_TOKEN")
    h = {"Accept": "application/json", "Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def base_url() -> str:
    return (config.env("BRIDGE_BASE_URL") or "https://percfectai.com").rstrip("/")


def wrap_prompt(text: str) -> str:
    body = (text or "").strip()
    if not body:
        return ""
    if "### BUILD_TASK" in body or "## Grok Build task" in body:
        return body
    return (
        "## Grok Build task\n"
        "**from:** Telegram Admin Architect\n"
        "**repo:** percfectstudios\n\n"
        "### BUILD_TASK\n"
        f"{body}\n\n"
        "### Instructions for Grok Build\n"
        "- Implement with minimal safe diffs.\n"
        "- Follow existing Flask / Jinja / JS patterns.\n"
        "- Do not invent secrets.\n"
        "- Summarize files changed and how to verify.\n"
    )


def queue_task(prompt: str, *, title: str = "") -> Dict[str, Any]:
    prompt = wrap_prompt(prompt)
    if not prompt:
        raise ValueError("Empty prompt")
    if not (config.env("GROK_BUILD_BRIDGE_TOKEN") or config.env("BRIDGE_TOKEN")):
        raise RuntimeError("Set GROK_BUILD_BRIDGE_TOKEN to queue builds.")
    with httpx.Client(timeout=60.0) as client:
        r = client.post(
            base_url() + "/studios/admin/build-tasks",
            headers=_headers(),
            json={"prompt": prompt, "title": title, "source": "Telegram", "auto_approve": True},
        )
        if r.status_code >= 400:
            raise RuntimeError(f"Queue failed {r.status_code}: {r.text[:300]}")
        return r.json()


def list_tasks(limit: int = 8) -> List[Dict[str, Any]]:
    if not (config.env("GROK_BUILD_BRIDGE_TOKEN") or config.env("BRIDGE_TOKEN")):
        return []
    with httpx.Client(timeout=30.0) as client:
        r = client.get(
            base_url() + f"/studios/admin/build-tasks?limit={limit}",
            headers=_headers(),
        )
        if r.status_code >= 400:
            raise RuntimeError(f"List failed {r.status_code}: {r.text[:200]}")
        data = r.json()
        return data.get("tasks") or []
