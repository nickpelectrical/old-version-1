"""WAN 2.2 on Replicate (not fal).

Models:
  T2V: wan-video/wan-2.2-t2v-fast
  I2V: wan-video/wan-2.2-i2v-fast

Auth: REPLICATE_API_TOKEN (or REPLICATE_API_KEY)

No fal. Product places this LAST under Extend on Videos page.
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional

import requests

REPLICATE_API = "https://api.replicate.com/v1"
MODEL_T2V = "wan-video/wan-2.2-t2v-fast"
MODEL_I2V = "wan-video/wan-2.2-i2v-fast"
MODEL_ID = "wan-2.2"


class ReplicateWanError(RuntimeError):
    pass


def is_configured() -> bool:
    return bool(_token())


def _token() -> str:
    return (
        (os.getenv("REPLICATE_API_TOKEN") or "").strip()
        or (os.getenv("REPLICATE_API_KEY") or "").strip()
    )


def _headers() -> Dict[str, str]:
    tok = _token()
    if not tok:
        raise ReplicateWanError("REPLICATE_API_TOKEN is not set")
    return {
        "Authorization": f"Token {tok}",
        "Content-Type": "application/json",
        "Prefer": "wait=60",
    }


def _extract_url(output: Any) -> Optional[str]:
    if output is None:
        return None
    if isinstance(output, str) and output.startswith("http"):
        return output
    if isinstance(output, list):
        for item in output:
            u = _extract_url(item)
            if u:
                return u
    if isinstance(output, dict):
        for k in ("url", "video", "output", "mp4"):
            if k in output:
                u = _extract_url(output[k])
                if u:
                    return u
    # File-like object from replicate package
    url = getattr(output, "url", None)
    if isinstance(url, str) and url.startswith("http"):
        return url
    return None


def generate_video_wan_replicate(
    prompt: str,
    *,
    image_url: Optional[str] = None,
    duration: int = 6,
    max_wait_sec: float = 480.0,
) -> Dict[str, Any]:
    """Run WAN 2.2 on Replicate. Returns {url, video: {url}, model}."""
    prompt = (prompt or "").strip()
    if not prompt:
        raise ReplicateWanError("Prompt is required")

    # Prefer official package when available
    try:
        import replicate as rep  # type: ignore
    except ImportError:
        rep = None

    model = MODEL_I2V if (image_url or "").strip() else MODEL_T2V
    inp: Dict[str, Any] = {"prompt": prompt}
    # Common optional knobs — ignored if model schema rejects (replicate returns 422)
    # Keep payload minimal for compatibility.
    if image_url:
        inp["image"] = image_url.strip()
        # some versions use image_url
        inp["image_url"] = image_url.strip()

    if rep is not None:
        os.environ.setdefault("REPLICATE_API_TOKEN", _token())
        try:
            # Minimal input first
            clean = {"prompt": prompt}
            if image_url:
                clean["image"] = image_url.strip()
            output = rep.run(model, input=clean)
            url = _extract_url(output)
            if not url:
                raise ReplicateWanError(f"Replicate returned no video URL: {type(output)}")
            return {"url": url, "video": {"url": url}, "model": MODEL_ID, "provider": "replicate"}
        except Exception as e:
            # fall through to raw HTTP
            last_pkg_err = str(e)
    else:
        last_pkg_err = "replicate package not installed"

    # Raw HTTP predictions API
    # Resolve latest version
    owner, name = model.split("/", 1)
    meta = requests.get(
        f"{REPLICATE_API}/models/{owner}/{name}",
        headers=_headers(),
        timeout=30,
    )
    if not meta.ok:
        raise ReplicateWanError(
            f"Replicate model lookup failed HTTP {meta.status_code}: {(meta.text or '')[:300]} "
            f"(pkg: {last_pkg_err})"
        )
    version = (meta.json().get("latest_version") or {}).get("id")
    if not version:
        raise ReplicateWanError("Replicate model has no latest_version")

    clean = {"prompt": prompt}
    if image_url:
        clean["image"] = image_url.strip()

    create = requests.post(
        f"{REPLICATE_API}/predictions",
        headers=_headers(),
        json={"version": version, "input": clean},
        timeout=45,
    )
    if not create.ok:
        raise ReplicateWanError(
            f"Replicate create failed HTTP {create.status_code}: {(create.text or '')[:400]}"
        )
    pred = create.json()
    pred_id = pred.get("id")
    status = (pred.get("status") or "").lower()
    if status == "succeeded":
        url = _extract_url(pred.get("output"))
        if url:
            return {"url": url, "video": {"url": url}, "model": MODEL_ID, "provider": "replicate"}

    if not pred_id:
        raise ReplicateWanError("Replicate create returned no prediction id")

    deadline = time.time() + max_wait_sec
    while time.time() < deadline:
        time.sleep(2.5)
        st = requests.get(
            f"{REPLICATE_API}/predictions/{pred_id}",
            headers=_headers(),
            timeout=30,
        )
        if not st.ok:
            continue
        body = st.json()
        status = (body.get("status") or "").lower()
        if status == "succeeded":
            url = _extract_url(body.get("output"))
            if not url:
                raise ReplicateWanError("Replicate succeeded with no video URL")
            return {
                "url": url,
                "video": {"url": url},
                "model": MODEL_ID,
                "provider": "replicate",
                "prediction_id": pred_id,
            }
        if status in ("failed", "canceled", "cancelled"):
            err = body.get("error") or status
            raise ReplicateWanError(f"Replicate WAN 2.2 {status}: {err}")

    raise ReplicateWanError(f"Replicate WAN 2.2 timed out after {int(max_wait_sec)}s")
