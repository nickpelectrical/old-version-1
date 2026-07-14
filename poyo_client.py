"""PoYo (poyo.ai) API client — video background removal.

Auth: POYO_API_KEY env (Bearer).
Docs: https://docs.poyo.ai
Model: poyo-ai/video-background-removal ($0.0035/sec).

Do NOT confuse with pollo.ai / pollo_client.py (rejected vendor).
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional

import requests

# Overridable for staging / regional endpoints
POYO_API_BASE = (os.environ.get("POYO_API_BASE") or "https://api.poyo.ai/v1").rstrip("/")
POYO_MODEL_BG_REMOVAL = "poyo-ai/video-background-removal"

# Polling defaults (video jobs can take a few minutes)
DEFAULT_POLL_INTERVAL_SEC = float(os.environ.get("POYO_POLL_INTERVAL") or 2.5)
DEFAULT_POLL_TIMEOUT_SEC = float(os.environ.get("POYO_POLL_TIMEOUT") or 600)


class PoyoError(RuntimeError):
    """Raised on PoYo API / task failures."""


def _api_key() -> str:
    key = (os.environ.get("POYO_API_KEY") or "").strip()
    if not key:
        raise PoyoError("POYO_API_KEY is not set")
    return key


def _headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def is_configured() -> bool:
    """True when POYO_API_KEY is present (client can attempt a call)."""
    return bool((os.environ.get("POYO_API_KEY") or "").strip())


def create_bg_removal_task(
    video_url: str,
    *,
    output_container_and_codec: str = "webm_vp9",
    preserve_audio: bool = True,
    background_color: str = "Transparent",
    timeout: float = 60,
) -> Dict[str, Any]:
    """POST async generation task for video background removal.

    Request shape (per product spec):
      {
        "model": "poyo-ai/video-background-removal",
        "input": {
          "video_url": "<public https url>",
          "output_container_and_codec": "webm_vp9",
          "preserve_audio": true,
          "background_color": "Transparent"
        }
      }
    """
    video_url = (video_url or "").strip()
    if not video_url.startswith("https://"):
        raise PoyoError("video_url must be a public https:// URL")

    payload = {
        "model": POYO_MODEL_BG_REMOVAL,
        "input": {
            "video_url": video_url,
            "output_container_and_codec": output_container_and_codec,
            "preserve_audio": bool(preserve_audio),
            "background_color": background_color,
        },
    }

    # Prefer /task (docs.poyo.ai standard async); fall through common aliases
    last_err: Optional[Exception] = None
    for path in ("/task", "/tasks", "/generate", "/generations"):
        url = f"{POYO_API_BASE}{path}"
        try:
            r = requests.post(url, json=payload, headers=_headers(), timeout=timeout)
        except requests.RequestException as e:
            last_err = e
            continue
        if r.status_code in (404, 405):
            last_err = PoyoError(f"PoYo {path} not found ({r.status_code})")
            continue
        if not r.ok:
            body = (r.text or "")[:400]
            raise PoyoError(f"PoYo create failed HTTP {r.status_code}: {body}")
        try:
            data = r.json()
        except Exception as e:
            raise PoyoError(f"PoYo create returned non-JSON: {e}") from e
        if not isinstance(data, dict):
            raise PoyoError("PoYo create returned unexpected payload")
        return data

    raise PoyoError(
        f"PoYo create endpoint unreachable at {POYO_API_BASE} "
        f"({last_err})"
    )


def _task_id_from_create(data: Dict[str, Any]) -> str:
    for key in ("id", "task_id", "taskId", "generation_id"):
        val = data.get(key)
        if val:
            return str(val)
    # Nested shapes
    for nest in ("task", "data", "result"):
        inner = data.get(nest)
        if isinstance(inner, dict):
            for key in ("id", "task_id", "taskId"):
                if inner.get(key):
                    return str(inner[key])
    raise PoyoError(f"PoYo create response missing task id: {list(data.keys())[:12]}")


def get_task(task_id: str, *, timeout: float = 45) -> Dict[str, Any]:
    """GET task status / result."""
    task_id = str(task_id or "").strip()
    if not task_id:
        raise PoyoError("empty task_id")

    last_err: Optional[Exception] = None
    for path in (f"/task/{task_id}", f"/tasks/{task_id}", f"/generations/{task_id}"):
        url = f"{POYO_API_BASE}{path}"
        try:
            r = requests.get(url, headers=_headers(), timeout=timeout)
        except requests.RequestException as e:
            last_err = e
            continue
        if r.status_code in (404, 405):
            last_err = PoyoError(f"PoYo poll {path} not found")
            continue
        if not r.ok:
            body = (r.text or "")[:400]
            raise PoyoError(f"PoYo poll failed HTTP {r.status_code}: {body}")
        try:
            data = r.json()
        except Exception as e:
            raise PoyoError(f"PoYo poll returned non-JSON: {e}") from e
        if not isinstance(data, dict):
            raise PoyoError("PoYo poll returned unexpected payload")
        return data

    raise PoyoError(f"PoYo poll endpoint unreachable ({last_err})")


def _status_of(data: Dict[str, Any]) -> str:
    raw = (
        data.get("status")
        or data.get("state")
        or (data.get("task") or {}).get("status")
        or (data.get("data") or {}).get("status")
        or ""
    )
    return str(raw).strip().lower()


def _output_video_url(data: Dict[str, Any]) -> Optional[str]:
    """Extract result video URL from completed task payload."""
    # Common shapes
    candidates = []
    out = data.get("output")
    if isinstance(out, str) and out.startswith("http"):
        candidates.append(out)
    if isinstance(out, dict):
        for k in ("video_url", "url", "video", "output_url", "result_url"):
            v = out.get(k)
            if isinstance(v, str):
                candidates.append(v)
            if isinstance(v, dict) and v.get("url"):
                candidates.append(v["url"])
        # output: [ {url} ]
        if isinstance(out.get("videos"), list):
            for item in out["videos"]:
                if isinstance(item, str):
                    candidates.append(item)
                elif isinstance(item, dict) and item.get("url"):
                    candidates.append(item["url"])
    if isinstance(out, list):
        for item in out:
            if isinstance(item, str):
                candidates.append(item)
            elif isinstance(item, dict):
                candidates.append(item.get("url") or item.get("video_url") or "")

    for k in ("video_url", "url", "result_url", "output_url"):
        v = data.get(k)
        if isinstance(v, str):
            candidates.append(v)

    result = data.get("result")
    if isinstance(result, dict):
        for k in ("video_url", "url", "output"):
            v = result.get(k)
            if isinstance(v, str):
                candidates.append(v)
            if isinstance(v, dict) and v.get("url"):
                candidates.append(v["url"])

    for c in candidates:
        c = (c or "").strip()
        if c.startswith("http://") or c.startswith("https://"):
            return c
    return None


def poll_until_done(
    task_id: str,
    *,
    interval_sec: float = DEFAULT_POLL_INTERVAL_SEC,
    timeout_sec: float = DEFAULT_POLL_TIMEOUT_SEC,
) -> Dict[str, Any]:
    """Poll task until succeeded/failed or timeout."""
    t0 = time.time()
    last: Dict[str, Any] = {}
    terminal_ok = {"succeeded", "success", "completed", "complete", "done", "finished"}
    terminal_bad = {"failed", "error", "canceled", "cancelled", "rejected"}

    while True:
        last = get_task(task_id)
        st = _status_of(last)
        if st in terminal_ok:
            return last
        if st in terminal_bad:
            err = (
                last.get("error")
                or last.get("message")
                or last.get("fail_reason")
                or st
            )
            raise PoyoError(f"PoYo task {task_id} {st}: {err}")
        if time.time() - t0 > timeout_sec:
            raise PoyoError(
                f"PoYo task {task_id} timed out after {timeout_sec:.0f}s (last status={st or '?'})"
            )
        time.sleep(max(0.5, float(interval_sec)))


def remove_video_background(
    video_url: str,
    *,
    output_container_and_codec: str = "webm_vp9",
    preserve_audio: bool = True,
    background_color: str = "Transparent",
    poll_interval_sec: float = DEFAULT_POLL_INTERVAL_SEC,
    poll_timeout_sec: float = DEFAULT_POLL_TIMEOUT_SEC,
) -> Dict[str, Any]:
    """Full flow: create task → poll → return result video URL.

    Returns:
      {
        "video_url": str,          # background-removed video
        "task_id": str,
        "engine": "poyo",
        "model": "poyo-ai/video-background-removal",
        "raw": dict,               # final poll payload (truncated use)
      }
    """
    created = create_bg_removal_task(
        video_url,
        output_container_and_codec=output_container_and_codec,
        preserve_audio=preserve_audio,
        background_color=background_color,
    )
    task_id = _task_id_from_create(created)

    # Some APIs return the result inline on create
    inline = _output_video_url(created)
    if inline and _status_of(created) in (
        "succeeded", "success", "completed", "complete", "done", "finished", ""
    ):
        # Only trust inline URL if status is terminal-ok or empty with URL
        st = _status_of(created)
        if st in ("succeeded", "success", "completed", "complete", "done", "finished") or (
            not st and inline
        ):
            if st in ("succeeded", "success", "completed", "complete", "done", "finished"):
                return {
                    "video_url": inline,
                    "task_id": task_id,
                    "engine": "poyo",
                    "model": POYO_MODEL_BG_REMOVAL,
                    "raw": created,
                }

    final = poll_until_done(
        task_id,
        interval_sec=poll_interval_sec,
        timeout_sec=poll_timeout_sec,
    )
    out_url = _output_video_url(final)
    if not out_url:
        raise PoyoError(
            f"PoYo task {task_id} completed but no video URL in response "
            f"(keys={list(final.keys())[:16]})"
        )
    return {
        "video_url": out_url,
        "task_id": task_id,
        "engine": "poyo",
        "model": POYO_MODEL_BG_REMOVAL,
        "raw": final,
    }
