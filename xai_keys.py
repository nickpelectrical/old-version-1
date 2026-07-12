"""xAI API key pool — one key per concurrent generation slot.

With many keys, sequential jobs used to ALWAYS use keys[0] (slot = active-1
when only one job runs). That made multi-key setups feel slower once a
"preferred" key sat in front of the pool. We round-robin instead so all keys
share load.

Put your 7 image/video-capable keys in XAI_API_KEYS (comma-separated).
"""

from __future__ import annotations

import os
import threading
from contextvars import ContextVar
from typing import List

_current: ContextVar[str | None] = ContextVar("xai_api_key", default=None)
_keys_cache: List[str] | None = None
_keys_lock = threading.Lock()
_rr_lock = threading.Lock()
_rr_index = 0


def _split_keys(raw: str) -> List[str]:
    if not raw:
        return []
    # commas and newlines both ok
    parts: List[str] = []
    for chunk in raw.replace("\n", ",").split(","):
        k = chunk.strip()
        if k and k not in parts:
            parts.append(k)
    return parts


def load_xai_keys() -> List[str]:
    """Load generation keys for image/video (and other studio jobs).

    Order of sources (all keys enter the pool; RR picks among them):
      1. XAI_API_KEYS — your multi-key pool (e.g. 7 keys)
      2. XAI_ALL_MODELS_KEY / XAI_FULL_API_KEY — optional extras (comma ok)
      3. XAI_API_KEY — single fallback
    """
    global _keys_cache
    with _keys_lock:
        if _keys_cache is not None:
            return _keys_cache
        keys: List[str] = []

        def _add_many(raw: str) -> None:
            for k in _split_keys(raw):
                if k not in keys:
                    keys.append(k)

        # Multi-key pool first so all N keys are actually used
        _add_many(os.getenv("XAI_API_KEYS") or "")
        _add_many(os.getenv("XAI_ALL_MODELS_KEY") or "")
        _add_many(os.getenv("XAI_FULL_API_KEY") or "")
        _add_many(os.getenv("XAI_IMAGE_VIDEO_KEY") or "")
        _add_many(os.getenv("XAI_GENERATE_API_KEY") or "")
        _add_many(os.getenv("XAI_API_KEY") or "")

        _keys_cache = keys
        return keys


def reload_xai_keys() -> List[str]:
    """Clear cache (tests / after env change)."""
    global _keys_cache, _rr_index
    with _keys_lock:
        _keys_cache = None
    with _rr_lock:
        _rr_index = 0
    return load_xai_keys()


def max_concurrent_jobs() -> int:
    keys = load_xai_keys()
    raw = (os.getenv("STUDIO_MAX_CONCURRENT_JOBS") or "").strip()
    if raw:
        cap = max(1, int(raw))
    elif keys:
        cap = len(keys)
    else:
        cap = 5
    if keys:
        # One parallel gen per key by default (best rate-limit behavior)
        return min(cap, len(keys))
    return cap


def next_key() -> str:
    """Round-robin across the whole pool (works for sequential + concurrent)."""
    global _rr_index
    keys = load_xai_keys()
    if not keys:
        fallback = (os.getenv("XAI_API_KEY") or "").strip()
        if not fallback:
            raise RuntimeError(
                "No XAI API keys configured (set XAI_API_KEYS or XAI_API_KEY)."
            )
        return fallback
    with _rr_lock:
        k = keys[_rr_index % len(keys)]
        _rr_index += 1
        return k


def key_for_slot(slot: int) -> str:
    """Back-compat: prefer round-robin so slot 0 is not always the same key."""
    return next_key()


def use_key(key: str):
    return _current.set(key)


def reset_key(token) -> None:
    _current.reset(token)


def get_api_key() -> str:
    k = _current.get()
    if k:
        return k
    # No active job context — still RR so scripts don't pin one key
    try:
        return next_key()
    except RuntimeError:
        fallback = (os.getenv("XAI_API_KEY") or "").strip()
        if not fallback:
            raise
        return fallback


def xai_headers() -> dict:
    return {
        "Authorization": f"Bearer {get_api_key()}",
        "Content-Type": "application/json",
    }


def image_model_ids() -> List[str]:
    """Image gen/edit model ids — fast first."""
    models: List[str] = []
    for m in (
        (os.getenv("XAI_IMAGE_MODEL") or "").strip(),
        "grok-imagine-image",
        (os.getenv("XAI_IMAGE_MODEL_QUALITY") or "").strip(),
        "grok-imagine-image-quality",
    ):
        if m and m not in models:
            models.append(m)
    return models


def video_model_ids() -> List[str]:
    """Video gen/extend model ids to try."""
    models: List[str] = []
    for m in (
        (os.getenv("XAI_VIDEO_MODEL") or "").strip(),
        "grok-imagine-video",
    ):
        if m and m not in models:
            models.append(m)
    return models
