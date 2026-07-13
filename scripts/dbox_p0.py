#!/usr/bin/env python3
"""
D-BOX P0 — smallest / fastest live-site incident probe.

When the site is down with users online, run THIS first (seconds), then agents.

  python3 scripts/dbox_p0.py
  python3 scripts/dbox_p0.py --hours 1 --json /tmp/dbox_p0.json

Never prints secret values. Keys: HANDOFFS/keys.txt or ~/claude/keys.txt
Exit 0 = probes ran (even if site unhealthy). Exit 2 = could not load keys for Render.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
KEY_CANDIDATES = [
    REPO / "HANDOFFS" / "keys.txt",
    Path.home() / "claude" / "keys.txt",
]

STUDIO = "https://percfectstudios.onrender.com"
HOME = "https://percfectai.com"

# Critical paths only — keep this list short for speed
PROBES = [
    ("studio_root", f"{STUDIO}/"),
    ("task_handlers", f"{STUDIO}/percfectstudios/task-handlers"),
    ("photos", f"{STUDIO}/percfectstudios/photos"),
    ("character", f"{STUDIO}/studios/percfectcharacter"),
    ("homepage", f"{HOME}/"),
]


def load_keys() -> tuple[dict[str, str], Path]:
    path = next((p for p in KEY_CANDIDATES if p.is_file()), None)
    if not path:
        return {}, Path("MISSING")
    out: dict[str, str] = {}
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out, path


def http_probe(name: str, url: str, timeout: float = 12.0) -> dict:
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Percfect-DBox-P0/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(8000)
            ms = int((time.perf_counter() - t0) * 1000)
            snippet = ""
            if name == "task_handlers":
                try:
                    snippet = json.loads(body.decode("utf-8", "replace"))
                except Exception:
                    snippet = body[:200].decode("utf-8", "replace")
            return {
                "name": name,
                "url": url,
                "ok": 200 <= r.status < 400,
                "status": r.status,
                "ms": ms,
                "body": snippet if name == "task_handlers" else None,
            }
    except urllib.error.HTTPError as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return {"name": name, "url": url, "ok": False, "status": e.code, "ms": ms, "error": "http"}
    except Exception as e:
        ms = int((time.perf_counter() - t0) * 1000)
        return {
            "name": name,
            "url": url,
            "ok": False,
            "status": 0,
            "ms": ms,
            "error": type(e).__name__,
        }


def api_get(url: str, api_key: str, timeout: float = 45.0) -> tuple[int, bytes]:
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def render_snapshot(api_key: str, service_id: str, hours: float) -> dict:
    out: dict = {"service_id": service_id, "deploys": [], "log_summary": {}, "interesting": {}}
    code, body = api_get(f"https://api.render.com/v1/services/{service_id}", api_key)
    if code != 200:
        out["error"] = f"service {code}"
        return out
    s = json.loads(body)
    s = s.get("service") or s
    owner_id = s.get("ownerId")
    out["name"] = s.get("name")
    out["plan"] = (s.get("serviceDetails") or {}).get("plan")
    out["ownerId"] = owner_id

    code, body = api_get(
        f"https://api.render.com/v1/services/{service_id}/deploys?limit=3", api_key
    )
    if code == 200:
        for d in json.loads(body)[:3]:
            dep = d.get("deploy") or d
            commit = dep.get("commit") or {}
            out["deploys"].append(
                {
                    "status": dep.get("status"),
                    "commit": (commit.get("id") or dep.get("commitId") or "")[:8],
                    "message": (commit.get("message") or "")[:80].replace("\n", " "),
                    "at": dep.get("finishedAt") or dep.get("createdAt"),
                }
            )

    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=hours)
    all_logs: list = []
    cursor_end = end
    for _ in range(3):  # max 3 pages — speed over depth
        params = {
            "ownerId": owner_id,
            "resource": service_id,
            "startTime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endTime": cursor_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": "100",
            "direction": "backward",
        }
        url = "https://api.render.com/v1/logs?" + urllib.parse.urlencode(params)
        code, body = api_get(url, api_key, timeout=60)
        if code != 200:
            break
        data = json.loads(body)
        batch = data.get("logs") or []
        if not batch:
            break
        all_logs.extend(batch)
        if not data.get("hasMore"):
            break
        next_end = data.get("nextEndTime") or batch[-1].get("timestamp")
        try:
            cursor_end = datetime.fromisoformat(next_end.replace("Z", "+00:00")) - timedelta(
                milliseconds=1
            )
        except Exception:
            break

    out["log_count"] = len(all_logs)
    status = Counter()
    paths = Counter()
    interesting = Counter()
    for e in all_logs:
        labels = {l["name"]: l["value"] for l in (e.get("labels") or []) if "name" in l}
        msg = e.get("message") or ""
        if labels.get("statusCode"):
            status[labels["statusCode"]] += 1
        if labels.get("path"):
            p = re.sub(
                r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                "{id}",
                labels["path"],
                flags=re.I,
            )
            paths[f"{labels.get('method', '?')} {p} →{labels.get('statusCode', '?')}"] += 1
        low = msg.lower()
        for key, pat in [
            ("timeout", r"timeout|timed out"),
            ("exception", r"exception|traceback"),
            ("content_mod", r"content-moderated|content filter"),
            ("job_fail", r"studio job .* failed"),
            ("gen_jobs_missing", r"generation_jobs table missing"),
            ("stripe", r"stripe|webhook|checkout"),
            ("500", r" 500 |\" 500 "),
        ]:
            if re.search(pat, low):
                interesting[key] += 1
    out["log_summary"] = {
        "status_codes": dict(status.most_common(10)),
        "top_paths": dict(paths.most_common(12)),
        "interesting": dict(interesting),
    }
    return out


def severity(probes: list[dict], render: dict | None) -> str:
    by = {p["name"]: p for p in probes}
    th = by.get("task_handlers") or {}
    home = by.get("homepage") or {}
    studio = by.get("studio_root") or {}
    if not studio.get("ok") and not th.get("ok"):
        return "P0_STUDIO_DOWN"
    if th.get("ok") is False and studio.get("ok"):
        return "P0_API_BAD"
    if not home.get("ok") and studio.get("ok"):
        return "P1_HOMEPAGE_ONLY"
    interesting = (render or {}).get("log_summary", {}).get("interesting") or {}
    if interesting.get("exception") or interesting.get("job_fail"):
        return "P1_ERRORS_IN_LOGS"
    if interesting.get("gen_jobs_missing"):
        return "P2_QUEUE_FALLBACK"
    return "P2_DEGRADED_OR_OK"


def print_report(probes: list[dict], render: dict | None, keys_path: Path, elapsed: float) -> None:
    sev = severity(probes, render)
    print("=" * 60)
    print("D-BOX P0 INCIDENT SNAPSHOT")
    print(f"time_utc={datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}  elapsed={elapsed:.1f}s")
    print(f"severity={sev}")
    print(f"keys_file={keys_path} (values not shown)")
    print("-" * 60)
    print("PROBES")
    for p in probes:
        flag = "OK " if p.get("ok") else "BAD"
        err = p.get("error") or ""
        print(f"  [{flag}] {p['name']:16} HTTP {p.get('status'):3}  {p.get('ms'):5}ms  {err}")
        if p.get("name") == "task_handlers" and isinstance(p.get("body"), dict):
            b = p["body"]
            print(
                f"         keys={b.get('key_count')} handlers={b.get('handler_count')} "
                f"jobs_live={b.get('jobs_live')}"
            )
    print("-" * 60)
    print("RENDER")
    if not render:
        print("  (skipped or no keys)")
    elif render.get("error"):
        print(f"  error={render['error']}")
    else:
        print(f"  service={render.get('name')} plan={render.get('plan')} logs={render.get('log_count')}")
        for d in render.get("deploys") or []:
            print(f"  deploy {d.get('status')} {d.get('commit')} {d.get('at')} {d.get('message')}")
        ls = render.get("log_summary") or {}
        print(f"  status_codes={ls.get('status_codes')}")
        print(f"  interesting={ls.get('interesting')}")
        print("  top_paths:")
        for path, n in list((ls.get("top_paths") or {}).items())[:8]:
            print(f"    {n:4} {path}")
    print("-" * 60)
    print("NEXT (orchestrator)")
    print("  1) Spawn Render + Supabase/Vercel + Debugger with THIS report pasted")
    print("  2) Reconvene → minimal fix → smoke → one push main if fix session")
    print("  3) Handoffs: HANDOFFS/OPS_RENDER.md | OPS_SUPABASE_VERCEL.md | OPS_DEBUGGER.md")
    print("=" * 60)


def main() -> int:
    ap = argparse.ArgumentParser(description="D-box P0 live incident probe")
    ap.add_argument("--hours", type=float, default=1.0, help="Render log lookback hours")
    ap.add_argument("--json", type=str, default="", help="Write full JSON report path")
    ap.add_argument("--no-render", action="store_true", help="HTTP probes only")
    args = ap.parse_args()

    t0 = time.perf_counter()
    keys, keys_path = load_keys()
    api_key = keys.get("RENDER_API_KEY") or ""
    service_id = keys.get("RENDER_SERVICE_ID") or "srv-d8tpb5n7f7vs73fdvur0"

    probes: list[dict] = []
    render: dict | None = None

    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(http_probe, n, u): n for n, u in PROBES}
        render_fut = None
        if not args.no_render and api_key:
            render_fut = ex.submit(render_snapshot, api_key, service_id, args.hours)
        for fut in as_completed(futs):
            probes.append(fut.result())
        probes.sort(key=lambda p: p["name"])
        if render_fut:
            try:
                render = render_fut.result()
            except Exception as e:
                render = {"error": type(e).__name__}

    elapsed = time.perf_counter() - t0
    print_report(probes, render, keys_path, elapsed)

    payload = {
        "severity": severity(probes, render),
        "elapsed_s": elapsed,
        "probes": probes,
        "render": render,
        "keys_path": str(keys_path),
    }
    out_path = args.json or "/tmp/dbox_p0.json"
    Path(out_path).write_text(json.dumps(payload, indent=2, default=str))
    print(f"json={out_path}")

    if not args.no_render and not api_key:
        print("WARN: no RENDER_API_KEY — HTTP probes only", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
