#!/usr/bin/env python3
"""
Level 3 Grok Build bridge worker.

Polls percfectai.com (or local) for the next admin build task, writes it to
ADMIN_QUEUE/current_task.md, and optionally runs a shell command.

Setup
-----
1. On Render (or local .env):
     GROK_BUILD_BRIDGE_TOKEN=long-random-secret
2. Locally:
     export GROK_BUILD_BRIDGE_TOKEN=same-secret
     export BRIDGE_BASE_URL=https://percfectai.com   # or http://127.0.0.1:5000
3. Run:
     python3 scripts/grok_build_bridge_worker.py

Optional — auto-run a coder command when a task is claimed:
     export GROK_BUILD_CMD='echo "Open Grok Build and paste ADMIN_QUEUE/current_task.md"'
     # or a custom CLI when you have one

Level 4 note: worker never force-pushes; it only claims/completes. You (or
Grok Build) open PRs manually unless GROK_BUILD_CMD does that safely.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE_DIR = ROOT / "ADMIN_QUEUE"
CURRENT = QUEUE_DIR / "current_task.md"
HISTORY = QUEUE_DIR / "history"


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def _api(method: str, path: str, body: dict | None = None) -> dict:
    base = _env("BRIDGE_BASE_URL", "https://percfectai.com").rstrip("/")
    token = _env("GROK_BUILD_BRIDGE_TOKEN") or _env("BRIDGE_TOKEN")
    if not token:
        raise SystemExit("Set GROK_BUILD_BRIDGE_TOKEN (same value as on the server).")
    url = base + path
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "GrokBuildBridgeWorker/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        err = e.read().decode()[:400]
        raise RuntimeError(f"HTTP {e.code} {path}: {err}") from e


def _write_task_file(task: dict) -> Path:
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY.mkdir(parents=True, exist_ok=True)
    tid = str(task.get("id") or "unknown")
    title = task.get("title") or "Build task"
    prompt = task.get("prompt") or ""
    text = (
        f"# {title}\n\n"
        f"**task_id:** `{tid}`\n"
        f"**status:** `{task.get('status')}`\n\n"
        f"---\n\n"
        f"{prompt}\n"
    )
    CURRENT.write_text(text, encoding="utf-8")
    snap = HISTORY / f"{tid}.md"
    snap.write_text(text, encoding="utf-8")
    return CURRENT


def once(poll_only: bool = False) -> bool:
    """Claim one task. Returns True if a task was claimed."""
    data = _api("POST", "/studios/admin/build-tasks/claim", {})
    task = data.get("task")
    if not task:
        print("No pending tasks.")
        return False
    path = _write_task_file(task)
    print(f"Claimed task {task.get('id')}: {task.get('title')}")
    print(f"Wrote {path}")
    print("--- prompt head ---")
    print((task.get("prompt") or "")[:500])
    print("-------------------")

    cmd = _env("GROK_BUILD_CMD")
    result = ""
    status = "done"
    if cmd and not poll_only:
        print(f"Running GROK_BUILD_CMD…")
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=int(_env("GROK_BUILD_TIMEOUT", "3600") or "3600"),
                env={**os.environ, "BUILD_TASK_ID": str(task.get("id") or "")},
            )
            result = (proc.stdout or "")[-8000:] + "\n" + (proc.stderr or "")[-2000:]
            if proc.returncode != 0:
                status = "failed"
                result = f"exit {proc.returncode}\n{result}"
        except Exception as e:
            status = "failed"
            result = f"worker error: {e}"
    else:
        result = (
            f"Task written to {path}.\n"
            "Open Grok Build in this repo and say: "
            "\"Implement the task in ADMIN_QUEUE/current_task.md\"\n"
            "When finished, re-run with --complete or set GROK_BUILD_CMD."
        )
        if poll_only or not cmd:
            # leave as running so human can complete
            print(result)
            print("Leaving task status=running until you POST complete (or use --complete).")
            return True

    _api(
        "POST",
        f"/studios/admin/build-tasks/{task.get('id')}/complete",
        {"status": status, "result": result[:50000]},
    )
    print(f"Marked {task.get('id')} → {status}")
    return True


def complete_manual(task_id: str, summary: str = "", failed: bool = False) -> None:
    _api(
        "POST",
        f"/studios/admin/build-tasks/{task_id}/complete",
        {
            "status": "failed" if failed else "done",
            "result": summary or "Completed via worker --complete",
        },
    )
    print("OK")


def main(argv: list[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--complete" in argv:
        # --complete <id> [summary...]
        try:
            i = argv.index("--complete")
            tid = argv[i + 1]
        except (ValueError, IndexError):
            print("Usage: --complete TASK_ID [summary words...]")
            return 2
        summary = " ".join(argv[i + 2 :])
        complete_manual(tid, summary, failed="--failed" in argv)
        return 0

    interval = int(_env("BRIDGE_POLL_SECONDS", "45") or "45")
    loop = "--loop" in argv
    poll_only = "--write-only" in argv or not _env("GROK_BUILD_CMD")

    if not loop:
        once(poll_only=poll_only)
        return 0

    print(f"Bridge worker looping every {interval}s → {_env('BRIDGE_BASE_URL', 'https://percfectai.com')}")
    while True:
        try:
            once(poll_only=poll_only)
        except Exception as e:
            print("poll error:", e)
        time.sleep(max(10, interval))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
