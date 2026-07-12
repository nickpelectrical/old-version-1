"""Admin agent reports for Grok Build.

When Vanessa/Mira/Sal fail or hand off to Sal, we log here.
Grok Build should read: GROK_AGENT_REPORTS.md in the repo root.
"""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_lock = threading.Lock()
_ROOT = Path(__file__).resolve().parent
_DATA_DIR = _ROOT / "data"
_FILE = _DATA_DIR / "agent_reports.json"
_MD = _ROOT / "GROK_AGENT_REPORTS.md"
_MAX = 80


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load() -> List[Dict[str, Any]]:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not _FILE.exists():
        return []
    try:
        raw = json.loads(_FILE.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def _write_grok_markdown(rows: List[Dict[str, Any]]) -> None:
    lines = [
        "# Agent reports for Grok Build",
        "",
        "Auto-updated when **Vanessa / Mira / Sal** fail or hand off work.",
        "",
        "**Grok Build:** when Nick says Sal/Vanessa broke, or “read the reports”, open this file.",
        "",
        f"_Last update: {_now()}_",
        "",
    ]
    if not rows:
        lines.append("_No reports yet._")
        lines.append("")
    for r in rows[:25]:
        lines.append(
            f"## {r.get('created_at', '')} · **{r.get('kind')}** · "
            f"`{r.get('agent')}` · ok={r.get('ok')}"
        )
        lines.append("")
        lines.append(f"- **Summary:** {r.get('summary')}")
        if r.get("model"):
            lines.append(f"- **Model:** `{r.get('model')}`")
        if r.get("user_message"):
            lines.append(f"- **User said:** {str(r.get('user_message'))[:500]}")
        if r.get("detail"):
            lines.append(f"- **Detail:** {str(r.get('detail'))[:1200]}")
        extra = r.get("extra") or {}
        if extra:
            lines.append(f"- **Extra:** `{json.dumps(extra)[:400]}`")
        lines.append("")
    try:
        _MD.write_text("\n".join(lines), encoding="utf-8")
    except Exception:
        pass


def _save(rows: List[Dict[str, Any]]) -> None:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = _FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    tmp.replace(_FILE)
    _write_grok_markdown(rows)


def add_report(
    *,
    kind: str,
    agent: str,
    summary: str,
    detail: str = "",
    message: str = "",
    model: str = "",
    ok: bool = False,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    row = {
        "id": str(uuid.uuid4()),
        "created_at": _now(),
        "kind": (kind or "info").strip().lower(),
        "agent": (agent or "?").strip().lower(),
        "ok": bool(ok),
        "summary": (summary or "")[:400],
        "detail": (detail or "")[:4000],
        "user_message": (message or "")[:1500],
        "model": (model or "")[:120],
        "extra": extra or {},
    }
    with _lock:
        rows = _load()
        rows.insert(0, row)
        _save(rows[:_MAX])
    return row


def list_reports(limit: int = 20, kind: Optional[str] = None) -> List[Dict[str, Any]]:
    limit = max(1, min(int(limit or 20), 50))
    with _lock:
        rows = _load()
    if kind:
        k = kind.strip().lower()
        rows = [r for r in rows if (r.get("kind") or "") == k]
    return rows[:limit]


def format_for_grok(limit: int = 15) -> str:
    rows = list_reports(limit=limit)
    if not rows:
        return "(No agent reports yet.)\nSee also GROK_AGENT_REPORTS.md in the repo."
    # Prefer markdown file content if present
    try:
        if _MD.exists():
            return _MD.read_text(encoding="utf-8")
    except Exception:
        pass
    lines = ["=== Percfect agent reports (for Grok Build) ===", ""]
    for r in rows:
        lines.append(
            f"{r.get('created_at')} · {r.get('kind')} · {r.get('agent')} · {r.get('summary')}"
        )
    return "\n".join(lines)
