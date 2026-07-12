"""xAI API key pool — one key per concurrent generation slot.

Prefer keys that unlock image+video (and chat) models. Restricted keys only
have *some* models, which made generate-image / generate-video flaky.
"""

from __future__ import annotations

import os
import threading
from contextvars import ContextVar
from typing import List

_current: ContextVar[str | None] = ContextVar("xai_api_key", default=None)
_keys_cache: List[str] | None = None
_keys_lock = threading.Lock()


def load_xai_keys() -> List[str]:
    """Load generation keys. Full/all-models keys first, then the multi-key pool."""
    global _keys_cache
    with _keys_lock:
        if _keys_cache is not None:
            return _keys_cache
        keys: List[str] = []

        def _add(k: str) -> None:
            k = (k or "").strip()
            if k and k not in keys:
                keys.append(k)

        # Full access first — image + video + chat models
        for env in (
            "XAI_ALL_MODELS_KEY",
            "XAI_FULL_API_KEY",
            "XAI_IMAGE_VIDEO_KEY",
            "XAI_GENERATE_API_KEY",
        ):
            _add(os.getenv(env) or "")

        multi = (os.getenv("XAI_API_KEYS") or "").strip()
        if multi:
            for part in multi.split(","):
                _add(part)

        _add(os.getenv("XAI_API_KEY") or "")

        _keys_cache = keys
        return keys


def reload_xai_keys() -> List[str]:
    """Clear cache (tests / after env change)."""
    global _keys_cache
    with _keys_lock:
        _keys_cache = None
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
        return min(cap, len(keys))
    return cap


def key_for_slot(slot: int) -> str:
    keys = load_xai_keys()
    if not keys:
        fallback = (os.getenv("XAI_API_KEY") or "").strip()
        if not fallback:
            raise RuntimeError(
                "No XAI API keys configured (set XAI_ALL_MODELS_KEY, XAI_API_KEY, or XAI_API_KEYS)."
            )
        return fallback
    return keys[slot % len(keys)]


def use_key(key: str):
    return _current.set(key)


def reset_key(token) -> None:
    _current.reset(token)


def get_api_key() -> str:
    k = _current.get()
    if k:
        return k
    keys = load_xai_keys()
    if keys:
        return keys[0]
    fallback = (os.getenv("XAI_API_KEY") or "").strip()
    if not fallback:
        raise RuntimeError("No XAI API keys configured.")
    return fallback


def xai_headers() -> dict:
    return {
        "Authorization": f"Bearer {get_api_key()}",
        "Content-Type": "application/json",
    }


def image_model_ids() -> List[str]:
    """Image gen/edit model ids — **fast first**.

    Default is only ``grok-imagine-image`` (quick). Quality is a last-resort
    fallback if the key rejects the fast model, not every request.
    """
    models: List[str] = []
    for m in (
        (os.getenv("XAI_IMAGE_MODEL") or "").strip(),
        "grok-imagine-image",  # default fast path
        (os.getenv("XAI_IMAGE_MODEL_QUALITY") or "").strip(),
        "grok-imagine-image-quality",  # only if fast model unavailable on key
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
