"""xAI API key pool — one key per concurrent generation slot."""

from __future__ import annotations

import os
import threading
from contextvars import ContextVar
from typing import List

_current: ContextVar[str | None] = ContextVar("xai_api_key", default=None)
_keys_cache: List[str] | None = None
_keys_lock = threading.Lock()


def load_xai_keys() -> List[str]:
    global _keys_cache
    with _keys_lock:
        if _keys_cache is not None:
            return _keys_cache
        keys: List[str] = []
        multi = (os.getenv("XAI_API_KEYS") or "").strip()
        if multi:
            keys = [k.strip() for k in multi.split(",") if k.strip()]
        single = (os.getenv("XAI_API_KEY") or "").strip()
        if single and single not in keys:
            keys.insert(0, single)
        _keys_cache = keys
        return keys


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
            raise RuntimeError("No XAI API keys configured (set XAI_API_KEY or XAI_API_KEYS).")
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