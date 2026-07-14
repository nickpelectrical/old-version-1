"""Pollo API client — cheap/fast image gen for Motion background fill.

Auth: POYO_API_KEY (env). Optional POLLO_API_KEY alias.
Override base/model via POLLO_API_BASE / POLLO_CHEAP_IMAGE_MODEL if SKUs change.
"""

from __future__ import annotations

import os
import time
from typing import List, Optional

import requests

POLLO_API_BASE = (os.environ.get("POLLO_API_BASE") or "https://pollo.ai/api/platform").rstrip("/")
# Cheap/fast default — env-overridable if Pollo renames the SKU
POLLO_CHEAP_IMAGE_MODEL = (
    os.environ.get("POLLO_CHEAP_IMAGE_MODEL") or "flux/schnell"
).strip()
POLLO_GENERATION_PATH = (os.environ.get("POLLO_GENERATION_PATH") or "").strip()


def get_api_key() -> str:
    return (
        os.environ.get("POYO_API_KEY")
        or os.environ.get("POLLO_API_KEY")
        or ""
    ).strip()


def pollo_available() -> bool:
    return bool(get_api_key())


def _headers(api_key: str) -> dict:
    return {
        "x-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _extract_url(payload) -> Optional[str]:
    """Pull first http(s) image URL from common Pollo response shapes."""
    if not payload:
        return None
    if isinstance(payload, str) and payload.startswith("http"):
        return payload
    if not isinstance(payload, dict):
        if isinstance(payload, list) and payload:
            return _extract_url(payload[0])
        return None
    for key in ("url", "imageUrl", "image_url", "outputUrl", "output_url"):
        v = payload.get(key)
        if isinstance(v, str) and v.startswith("http"):
            return v
        if isinstance(v, (dict, list)):
            u = _extract_url(v)
            if u:
                return u
    for key in ("generations", "data", "outputs", "images", "result", "output"):
        v = payload.get(key)
        if v is None:
            continue
        u = _extract_url(v)
        if u:
            return u
    return None


def _submit_generation(
    api_key: str,
    prompt: str,
    image_url: Optional[str] = None,
) -> str:
    """Submit image task; return taskId or sync:<url> when response is immediate."""
    model = POLLO_CHEAP_IMAGE_MODEL
    inp = {
        "prompt": prompt,
        "aspectRatio": "1:1",
    }
    if image_url:
        # img2img / edit — keep plate, fill removal holes
        inp["image"] = image_url
        inp["imageUrl"] = image_url
        inp["strength"] = 0.55

    if POLLO_GENERATION_PATH:
        url = f"{POLLO_API_BASE}/{POLLO_GENERATION_PATH.lstrip('/')}"
    else:
        url = f"{POLLO_API_BASE}/generation/{model}"

    body = {"input": inp, "model": model}
    r = requests.post(url, json=body, headers=_headers(api_key), timeout=60)

    if r.status_code >= 400:
        # Alternate task endpoint used by some Pollo platform versions
        alt = f"{POLLO_API_BASE}/generation/task"
        r2 = requests.post(
            alt,
            json={"model": model, "input": inp},
            headers=_headers(api_key),
            timeout=60,
        )
        if r2.status_code >= 400:
            raise RuntimeError(
                f"Pollo submit failed HTTP {r.status_code}: {(r.text or '')[:280]} "
                f"| alt HTTP {r2.status_code}: {(r2.text or '')[:180]}"
            )
        r = r2

    try:
        data = r.json() if r.content else {}
    except Exception:
        data = {}

    immediate = _extract_url(data)
    task_id = (
        data.get("taskId")
        or data.get("task_id")
        or data.get("id")
        or (data.get("data") or {}).get("taskId")
        or (data.get("data") or {}).get("task_id")
        or (data.get("data") or {}).get("id")
    )
    if immediate and not task_id:
        return f"sync:{immediate}"
    if not task_id:
        if immediate:
            return f"sync:{immediate}"
        raise RuntimeError(f"Pollo submit returned no taskId: {str(data)[:300]}")
    return str(task_id)


def _poll_task(api_key: str, task_id: str, timeout: float = 120.0) -> str:
    if task_id.startswith("sync:"):
        return task_id[5:]

    status_urls = [
        f"{POLLO_API_BASE}/generation/{task_id}/status",
        f"{POLLO_API_BASE}/generation/task/{task_id}",
        f"{POLLO_API_BASE}/generation/{task_id}",
    ]
    deadline = time.time() + max(15.0, float(timeout))
    last_err = None

    while time.time() < deadline:
        for url in status_urls:
            try:
                r = requests.get(url, headers=_headers(api_key), timeout=30)
                if r.status_code == 404:
                    continue
                r.raise_for_status()
                data = r.json() if r.content else {}
                nested = data.get("data") if isinstance(data.get("data"), dict) else {}
                status = (
                    data.get("status")
                    or data.get("state")
                    or (nested or {}).get("status")
                    or (nested or {}).get("state")
                    or ""
                )
                status_l = str(status).lower()
                if status_l in (
                    "succeed",
                    "succeeded",
                    "success",
                    "completed",
                    "done",
                    "finished",
                ):
                    u = _extract_url(data) or _extract_url(nested)
                    if u:
                        return u
                    raise RuntimeError(
                        f"Pollo task succeeded but no image URL: {str(data)[:300]}"
                    )
                if status_l in (
                    "failed",
                    "fail",
                    "error",
                    "canceled",
                    "cancelled",
                ):
                    raise RuntimeError(f"Pollo task failed: {str(data)[:400]}")
                # waiting / processing — keep polling
                last_err = None
                break
            except RuntimeError:
                raise
            except Exception as e:
                last_err = e
                continue
        time.sleep(2.0)

    raise RuntimeError(f"Pollo task timed out ({task_id}): {last_err}")


def generate_image_pollo(
    prompt: str,
    image_url: Optional[str] = None,
    image_urls: Optional[List[str]] = None,
    timeout: float = 120.0,
    api_key: Optional[str] = None,
) -> str:
    """Generate/edit via Pollo cheap model. Returns a public image URL.

    Motion BG fill passes plate seed(s); first ref is used as img2img input.
    """
    key = (api_key or get_api_key()).strip()
    if not key:
        raise RuntimeError("POYO_API_KEY not set")

    refs = [u for u in (image_urls or []) if u]
    if image_url and image_url not in refs:
        refs = [image_url] + refs
    primary = refs[0] if refs else image_url

    task_id = _submit_generation(key, prompt, image_url=primary)
    return _poll_task(key, task_id, timeout=timeout)
