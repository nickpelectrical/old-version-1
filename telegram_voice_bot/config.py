"""Load env from process + optional percfectstudios/.env"""

from __future__ import annotations

import os
from pathlib import Path


def load_dotenv() -> None:
    root = Path(__file__).resolve().parents[1]
    env_path = root / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def admin_ids() -> set[int]:
    raw = env("TELEGRAM_ADMIN_IDS") or env("TELEGRAM_ADMIN_ID")
    out: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            out.add(int(part))
    return out


def xai_key() -> str:
    for k in (
        "XAI_DEBUG_SUPPORT_API_KEY",
        "XAI_SUPPORT_API_KEY",
        "XAI_FULL_API_KEY",
        "XAI_USER_SUPPORT_API_KEY",
        "XAI_API_KEY",
    ):
        v = env(k)
        if v:
            return v
    return ""


def multiagent_model() -> str:
    return (
        env("XAI_ADMIN_MULTIAGENT_MODEL")
        or env("XAI_DEBUG_SUPPORT_MODEL")
        or "grok-4.20-multi-agent-0309"
    )
