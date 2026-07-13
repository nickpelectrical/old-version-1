#!/usr/bin/env python3
"""Pull Render logs using HANDOFFS/keys.txt — never print secret values.

Usage:
  python3 pull_render_logs.py --hours 6 --summary
  python3 pull_render_logs.py --hours 2 --grep "timeout|Exception|failed"
  python3 pull_render_logs.py --deploys
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]  # percfectstudios/
KEY_CANDIDATES = [
    REPO / "HANDOFFS" / "keys.txt",
    Path.home() / "claude" / "keys.txt",
]


def load_keys() -> dict[str, str]:
    path = next((p for p in KEY_CANDIDATES if p.is_file()), None)
    if not path:
        sys.exit(f"No keys file found. Tried: {KEY_CANDIDATES}")
    out: dict[str, str] = {}
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def api_get(url: str, api_key: str) -> tuple[int, bytes]:
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=2.0)
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--pages", type=int, default=6)
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--deploys", action="store_true")
    ap.add_argument("--grep", type=str, default="")
    ap.add_argument("--out", type=str, default="/tmp/percfect_render_logs.json")
    args = ap.parse_args()

    keys = load_keys()
    api_key = keys.get("RENDER_API_KEY") or ""
    service_id = keys.get("RENDER_SERVICE_ID") or "srv-d8tpb5n7f7vs73fdvur0"
    if not api_key:
        sys.exit("RENDER_API_KEY missing from keys file")

    print(f"keys_source=ok service_id={service_id} api_key_len={len(api_key)}")

    code, body = api_get(f"https://api.render.com/v1/services/{service_id}", api_key)
    if code != 200:
        sys.exit(f"service lookup failed {code}: {body[:200]!r}")
    svc = json.loads(body)
    s = svc.get("service") or svc
    owner_id = s.get("ownerId")
    print(f"service={s.get('name')} ownerId={owner_id} plan={(s.get('serviceDetails') or {}).get('plan')}")

    if args.deploys or args.summary:
        code, body = api_get(
            f"https://api.render.com/v1/services/{service_id}/deploys?limit=5", api_key
        )
        if code == 200:
            for d in json.loads(body)[:5]:
                dep = d.get("deploy") or d
                commit = dep.get("commit") or {}
                cid = (commit.get("id") or dep.get("commitId") or "")[:8]
                msg = (commit.get("message") or "")[:70].replace("\n", " ")
                print(f"deploy {dep.get('status')} {cid} {dep.get('finishedAt') or dep.get('createdAt')} {msg}")

    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=args.hours)
    all_logs: list[dict] = []
    cursor_end = end
    for page in range(args.pages):
        params = {
            "ownerId": owner_id,
            "resource": service_id,
            "startTime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endTime": cursor_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "limit": str(args.limit),
            "direction": "backward",
        }
        url = "https://api.render.com/v1/logs?" + urllib.parse.urlencode(params)
        code, body = api_get(url, api_key)
        if code != 200:
            print(f"logs page {page} failed {code}: {body[:200]!r}")
            break
        data = json.loads(body)
        batch = data.get("logs") or []
        if not batch:
            break
        all_logs.extend(batch)
        print(f"page {page}: {len(batch)} logs oldest={batch[-1].get('timestamp')}")
        if not data.get("hasMore"):
            break
        next_end = data.get("nextEndTime") or batch[-1].get("timestamp")
        try:
            cursor_end = datetime.fromisoformat(next_end.replace("Z", "+00:00")) - timedelta(
                milliseconds=1
            )
        except Exception:
            break

    Path(args.out).write_text(json.dumps({"logs": all_logs}, indent=0))
    print(f"wrote {args.out} count={len(all_logs)}")

    if args.grep:
        rx = re.compile(args.grep, re.I)
        hits = 0
        for e in all_logs:
            msg = e.get("message") or ""
            if rx.search(msg):
                hits += 1
                print(e.get("timestamp"), msg[:280])
                print("---")
                if hits >= 40:
                    print(f"(truncated at 40 of matching)")
                    break
        print(f"grep_hits={hits}")

    if args.summary:
        status = Counter()
        paths = Counter()
        interesting = Counter()
        for e in all_logs:
            labels = {l["name"]: l["value"] for l in (e.get("labels") or []) if "name" in l}
            msg = e.get("message") or ""
            if labels.get("path"):
                p = re.sub(
                    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                    "{id}",
                    labels["path"],
                    flags=re.I,
                )
                st = labels.get("statusCode") or "?"
                method = labels.get("method") or "?"
                status[st] += 1
                paths[f"{method} {p} →{st}"] += 1
            low = msg.lower()
            for key, pat in [
                ("timeout", r"timeout|timed out"),
                ("exception", r"exception|traceback"),
                ("content_mod", r"content-moderated|content filter|moderat"),
                ("job_fail", r"studio job .* failed"),
                ("gen_jobs_missing", r"generation_jobs table missing"),
                ("404", r" 404 |statusCode.: .404"),
                ("500", r" 500 |statusCode.: .500"),
            ]:
                if re.search(pat, low):
                    interesting[key] += 1
        print("=== status codes ===")
        for k, v in status.most_common(15):
            print(f"  {v:4d} {k}")
        print("=== top paths ===")
        for k, v in paths.most_common(25):
            print(f"  {v:4d} {k}")
        print("=== interesting ===")
        for k, v in interesting.most_common():
            print(f"  {v:4d} {k}")


if __name__ == "__main__":
    main()
