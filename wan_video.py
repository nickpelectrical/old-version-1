"""WAN 2.2 video generation via fal.ai (moderated by default).

Product:
  - Model id UI: "wan-2.2" (first model on Videos page)
  - Endpoint T2V: fal-ai/wan/v2.2-a14b/text-to-video
  - Endpoint I2V: fal-ai/wan/v2.2-a14b/image-to-video
  - Content moderation ON by default (enable_safety_checker=True)
  - Expressive / unmoderated path is paywalled (caller enforces purchase)

Auth: FAL_KEY env (Key id:secret)
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional

import requests

FAL_QUEUE = "https://queue.fal.run"
WAN_T2V = "fal-ai/wan/v2.2-a14b/text-to-video"
WAN_I2V = "fal-ai/wan/v2.2-a14b/image-to-video"

# UI / product constants — LAST on Videos page, never the default generator
MODEL_ID = "wan-2.2"
MODEL_LABEL = "WAN 2.2"
MODEL_TAGLINE = "Last model on Videos page · moderated by default · more expressive when unlocked"


class WanVideoError(RuntimeError):
    def __init__(self, message: str, *, moderation_blocked: bool = False):
        super().__init__(message)
        self.moderation_blocked = moderation_blocked


def is_configured() -> bool:
    return bool((os.getenv("FAL_KEY") or "").strip())


def _headers() -> Dict[str, str]:
    key = (os.getenv("FAL_KEY") or "").strip()
    if not key:
        raise WanVideoError("FAL_KEY not configured — WAN 2.2 unavailable.")
    return {
        "Authorization": f"Key {key}",
        "Content-Type": "application/json",
    }


def _duration_to_num_frames(duration: int, fps: int = 16) -> int:
    """Map seconds → frame count (WAN allows 17–161)."""
    duration = max(2, min(10, int(duration or 5)))
    frames = int(duration * fps) + 1
    # must be odd-ish range; clamp
    frames = max(17, min(161, frames))
    # keep near multiples that work well with default interpolator
    if frames % 2 == 0:
        frames += 1
    return frames


def _looks_like_moderation(text: str) -> bool:
    low = (text or "").lower()
    return any(
        k in low
        for k in (
            "moderat",
            "safety",
            "nsfw",
            "policy",
            "blocked",
            "rejected",
            "content filter",
            "datainspection",
            "infringement",
            "unsafe",
            "flagged",
        )
    )


def generate_video_wan(
    prompt: str,
    *,
    image_url: Optional[str] = None,
    duration: int = 6,
    moderated: bool = True,
    resolution: str = "720p",
    aspect_ratio: str = "16:9",
    max_wait_sec: float = 480.0,
) -> Dict[str, Any]:
    """Generate a video with WAN 2.2 on fal.

    Returns dict shaped like xAI helpers: {"url": "...", "video": {"url": "..."}, "model": "wan-2.2"}
    """
    prompt = (prompt or "").strip()
    if not prompt:
        raise WanVideoError("Prompt is required.")

    headers = _headers()
    moderated = bool(moderated)
    fps = 16
    num_frames = _duration_to_num_frames(duration, fps)

    endpoint = WAN_I2V if (image_url or "").strip() else WAN_T2V
    payload: Dict[str, Any] = {
        "prompt": prompt,
        "num_frames": num_frames,
        "frames_per_second": fps,
        "resolution": resolution if resolution in ("480p", "580p", "720p") else "720p",
        "aspect_ratio": aspect_ratio if aspect_ratio in ("16:9", "9:16", "1:1", "auto") else "16:9",
        "enable_safety_checker": moderated,
        "enable_output_safety_checker": moderated,
        "enable_prompt_expansion": False,
        "acceleration": "regular",
        "video_quality": "high",
        "video_write_mode": "balanced",
    }
    if image_url:
        payload["image_url"] = image_url.strip()
        if payload["aspect_ratio"] == "16:9":
            payload["aspect_ratio"] = "auto"

    try:
        resp = requests.post(
            f"{FAL_QUEUE}/{endpoint}",
            json=payload,
            headers=headers,
            timeout=45,
        )
    except requests.RequestException as e:
        raise WanVideoError(f"WAN 2.2 network error: {e}") from e

    if not resp.ok:
        body = (resp.text or "")[:500]
        raise WanVideoError(
            f"WAN 2.2 submit failed HTTP {resp.status_code}: {body}",
            moderation_blocked=_looks_like_moderation(body),
        )

    job = resp.json() if resp.content else {}
    # Immediate complete
    video_url = _extract_video_url(job)
    if video_url:
        return {"url": video_url, "video": {"url": video_url}, "model": MODEL_ID, "moderated": moderated}

    status_url = job.get("status_url")
    result_url = job.get("response_url")
    request_id = job.get("request_id") or job.get("requestId")
    if not status_url and request_id:
        status_url = f"{FAL_QUEUE}/{endpoint}/requests/{request_id}/status"
        result_url = f"{FAL_QUEUE}/{endpoint}/requests/{request_id}"
    if not status_url or not result_url:
        raise WanVideoError(f"WAN 2.2 queue missing status URLs: {list(job.keys())[:12]}")

    deadline = time.time() + max_wait_sec
    last_err = ""
    while time.time() < deadline:
        try:
            st = requests.get(status_url, headers=headers, timeout=30)
            if not st.ok:
                last_err = f"status HTTP {st.status_code}"
                time.sleep(2.5)
                continue
            body = st.json() if st.content else {}
            status = str(body.get("status") or "").upper()
            if status == "COMPLETED":
                result = requests.get(result_url, headers=headers, timeout=90)
                if not result.ok:
                    text = (result.text or "")[:400]
                    raise WanVideoError(
                        f"WAN 2.2 result error HTTP {result.status_code}: {text}",
                        moderation_blocked=_looks_like_moderation(text),
                    )
                data = result.json() if result.content else {}
                video_url = _extract_video_url(data)
                if not video_url:
                    raise WanVideoError("WAN 2.2 completed with no video URL")
                return {
                    "url": video_url,
                    "video": {"url": video_url},
                    "model": MODEL_ID,
                    "moderated": moderated,
                    "request_id": request_id,
                }
            if status in ("FAILED", "CANCELLED", "ERROR"):
                err = str(body.get("error") or body.get("message") or status)
                raise WanVideoError(
                    f"WAN 2.2 {status.lower()}: {err}",
                    moderation_blocked=_looks_like_moderation(err),
                )
        except WanVideoError:
            raise
        except Exception as e:
            last_err = str(e)
        time.sleep(3.0)

    raise WanVideoError(f"WAN 2.2 timed out after {int(max_wait_sec)}s ({last_err})")


def _extract_video_url(data: Dict[str, Any]) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    v = data.get("video")
    if isinstance(v, dict) and v.get("url"):
        return str(v["url"])
    if isinstance(v, str) and v.startswith("http"):
        return v
    for nest in ("response", "data", "output", "result"):
        inner = data.get(nest)
        if isinstance(inner, dict):
            u = _extract_video_url(inner)
            if u:
                return u
    for k in ("video_url", "url", "output_url"):
        u = data.get(k)
        if isinstance(u, str) and u.startswith("http") and (".mp4" in u or "video" in u):
            return u
    return None
