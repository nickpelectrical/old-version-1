"""PoYo (poyo.ai) API client — video background removal + Meshy-6 3D.

Auth: POYO_API_KEY env (Bearer).
Docs: https://docs.poyo.ai
Models:
  - poyo-ai/video-background-removal ($0.0035/sec)
  - meshy-6-image-to-3d (image → rigged GLB; ~60 credits)

Do NOT confuse with pollo.ai / pollo_client.py (rejected vendor).
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional, Union

import requests

# Overridable for staging / regional endpoints
POYO_API_BASE = (os.environ.get("POYO_API_BASE") or "https://api.poyo.ai/v1").rstrip("/")
POYO_MODEL_BG_REMOVAL = "poyo-ai/video-background-removal"
POYO_MODEL_MESHY_6 = "meshy-6-image-to-3d"

# Polling defaults (video / 3D jobs can take a few minutes)
DEFAULT_POLL_INTERVAL_SEC = float(os.environ.get("POYO_POLL_INTERVAL") or 2.5)
DEFAULT_POLL_TIMEOUT_SEC = float(os.environ.get("POYO_POLL_TIMEOUT") or 600)
# 3D image-to-mesh is slower than video BG removal
DEFAULT_MESHY_POLL_TIMEOUT_SEC = float(os.environ.get("POYO_MESHY_POLL_TIMEOUT") or 900)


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


def create_meshy_task(
    image_url_or_file: Union[str, Any],
    options: Optional[Dict[str, Any]] = None,
    *,
    timeout: float = 60,
) -> Dict[str, Any]:
    """POST async Meshy-6 image-to-3D task (model id meshy-6-image-to-3d).

    Args:
      image_url_or_file: public https image URL (preferred). Local file paths
        are rejected — rehost first so PoYo can fetch the image.
      options: optional controls (all optional; sensible defaults applied):
        - topology: str (e.g. "triangle" | "quad")
        - target_polycount: int
        - enable_texture / texture: bool (default True)
        - enable_pbr / pbr: bool (default True)
        - enable_rigging / rig / rigging: bool (default True)
        - enable_animation / animation: bool (default False)
        - name: str (metadata only; not always sent upstream)

    Returns:
      Raw create-task JSON (includes task id).

    Docs: https://poyo.ai/models/meshy-6-3d
    Cost: ~60 PoYo credits per generation.
    """
    opts = dict(options or {})

    # Resolve image URL
    image_url = ""
    if isinstance(image_url_or_file, str):
        image_url = image_url_or_file.strip()
    elif image_url_or_file is not None:
        # File-like not supported at API layer — caller must rehost
        raise PoyoError(
            "create_meshy_task requires a public https image URL; "
            "rehost uploads before calling"
        )

    if not (image_url.startswith("https://") or image_url.startswith("http://")):
        raise PoyoError("image_url must be a public http(s):// URL")

    def _bool(key_primary: str, *aliases: str, default: bool = True) -> bool:
        for k in (key_primary,) + aliases:
            if k in opts and opts[k] is not None:
                return bool(opts[k])
        return default

    enable_texture = _bool("enable_texture", "texture", default=True)
    enable_pbr = _bool("enable_pbr", "pbr", default=True)
    enable_rigging = _bool("enable_rigging", "rigging", "rig", default=True)
    enable_animation = _bool("enable_animation", "animation", default=False)

    input_body: Dict[str, Any] = {
        "image_url": image_url,
        "enable_texture": enable_texture,
        "enable_pbr": enable_pbr,
        "enable_rigging": enable_rigging,
        "enable_animation": enable_animation,
    }

    # Optional numeric / string controls
    if opts.get("topology"):
        input_body["topology"] = str(opts["topology"])
    if opts.get("target_polycount") is not None:
        try:
            input_body["target_polycount"] = int(opts["target_polycount"])
        except (TypeError, ValueError):
            pass
    # Some gateways use shorter key names — send both when set
    if enable_rigging:
        input_body["rigging"] = True
    if enable_texture:
        input_body["texture"] = True
    if enable_pbr:
        input_body["pbr"] = True

    payload = {
        "model": POYO_MODEL_MESHY_6,
        "input": input_body,
    }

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
            raise PoyoError(f"PoYo Meshy create failed HTTP {r.status_code}: {body}")
        try:
            data = r.json()
        except Exception as e:
            raise PoyoError(f"PoYo Meshy create returned non-JSON: {e}") from e
        if not isinstance(data, dict):
            raise PoyoError("PoYo Meshy create returned unexpected payload")
        return data

    raise PoyoError(
        f"PoYo Meshy create endpoint unreachable at {POYO_API_BASE} "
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


def _collect_url_candidates(data: Dict[str, Any]) -> list:
    """Walk common PoYo result shapes and collect URL-like strings."""
    candidates = []

    def _push(v: Any) -> None:
        if isinstance(v, str) and v.strip():
            candidates.append(v.strip())
        elif isinstance(v, dict):
            for kk in (
                "url",
                "glb_url",
                "model_url",
                "mesh_url",
                "output_url",
                "result_url",
                "video_url",
                "file",
                "href",
            ):
                if v.get(kk):
                    _push(v.get(kk))
            # nested model/mesh objects
            for kk in ("model", "mesh", "glb", "asset", "file"):
                if isinstance(v.get(kk), (str, dict)):
                    _push(v.get(kk))
        elif isinstance(v, list):
            for item in v:
                _push(item)

    for k in (
        "output",
        "result",
        "data",
        "outputs",
        "assets",
        "files",
        "models",
        "glb_url",
        "model_url",
        "mesh_url",
        "url",
        "output_url",
        "result_url",
    ):
        if k in data:
            _push(data.get(k))

    # Nested task/data envelopes
    for nest in ("task", "data", "result"):
        inner = data.get(nest)
        if isinstance(inner, dict):
            for k in ("output", "outputs", "glb_url", "model_url", "url", "assets"):
                if k in inner:
                    _push(inner.get(k))

    return candidates


def _output_glb_url(data: Dict[str, Any]) -> Optional[str]:
    """Extract result GLB / 3D model URL from completed Meshy task payload."""
    candidates = _collect_url_candidates(data)

    # Prefer explicit .glb links
    for c in candidates:
        cl = c.lower().split("?", 1)[0]
        if cl.startswith("http://") or cl.startswith("https://"):
            if cl.endswith(".glb") or ".glb" in cl or "glb" in cl:
                return c

    # Next: any model-ish URL (some CDNs omit extension)
    for c in candidates:
        cl = c.lower()
        if not (cl.startswith("http://") or cl.startswith("https://")):
            continue
        if any(ext in cl for ext in (".glb", ".gltf", ".fbx", ".obj", "model", "mesh", "3d")):
            return c

    # Last resort: first https URL that is not an image/video thumbnail
    for c in candidates:
        cl = c.lower().split("?", 1)[0]
        if not (c.startswith("http://") or c.startswith("https://")):
            continue
        if any(cl.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm")):
            continue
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


def generate_meshy_character(
    image_url: str,
    options: Optional[Dict[str, Any]] = None,
    *,
    poll_interval_sec: float = DEFAULT_POLL_INTERVAL_SEC,
    poll_timeout_sec: float = DEFAULT_MESHY_POLL_TIMEOUT_SEC,
) -> Dict[str, Any]:
    """Full flow: create Meshy-6 task → poll → return GLB URL.

    Returns:
      {
        "glb_url": str,
        "task_id": str,
        "engine": "poyo",
        "model": "meshy-6-image-to-3d",
        "raw": dict,
      }
    """
    created = create_meshy_task(image_url, options=options)
    task_id = _task_id_from_create(created)

    inline = _output_glb_url(created)
    st = _status_of(created)
    terminal_ok = {"succeeded", "success", "completed", "complete", "done", "finished"}
    if inline and st in terminal_ok:
        return {
            "glb_url": inline,
            "task_id": task_id,
            "engine": "poyo",
            "model": POYO_MODEL_MESHY_6,
            "raw": created,
        }

    final = poll_until_done(
        task_id,
        interval_sec=poll_interval_sec,
        timeout_sec=poll_timeout_sec,
    )
    out_url = _output_glb_url(final)
    if not out_url:
        raise PoyoError(
            f"PoYo Meshy task {task_id} completed but no GLB URL in response "
            f"(keys={list(final.keys())[:16]})"
        )
    return {
        "glb_url": out_url,
        "task_id": task_id,
        "engine": "poyo",
        "model": POYO_MODEL_MESHY_6,
        "raw": final,
    }
