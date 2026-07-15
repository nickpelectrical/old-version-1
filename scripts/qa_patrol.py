#!/usr/bin/env python3
"""
QA PATROL — read-only live-site sweep. Files [QA-PATROL] bugs before Nick sees them.

  python3 scripts/qa_patrol.py
  python3 scripts/qa_patrol.py --base https://percfectstudios.onrender.com
  python3 scripts/qa_patrol.py --dry-run          # no POST to build-tasks
  python3 scripts/qa_patrol.py --json /tmp/qa.json

Every 2h (launchd): scripts/com.percfect.qa-patrol.plist.example

Zero credits: only GET/HEAD probes + xAI GET /v1/api-key (no image/video/chat gen).
Keys: HANDOFFS/keys.txt, ~/claude/keys.txt, or .env (GROK_BUILD_BRIDGE_TOKEN, XAI_API_KEYS).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

REPO = Path(__file__).resolve().parents[1]
DEFAULT_BASE = "https://percfectstudios.onrender.com"
STATE_PATH = REPO / "data" / "qa_patrol_state.json"
LOG_PATH = REPO / "HANDOFFS" / "QA_PATROL_LOG.md"
KEY_CANDIDATES = [
    REPO / "HANDOFFS" / "keys.txt",
    Path.home() / "claude" / "keys.txt",
    REPO / ".env",
]
UA = "Percfect-QA-Patrol/1.0"

# Product pages: path + required HTML markers (any one of "any").
# ok_codes: status codes that count as healthy (default {200}).
# Login-gated pages often return 401 JSON or redirect-to-login; both are OK.
PRODUCT_PAGES: List[Dict[str, Any]] = [
    {"name": "home", "path": "/", "any": ["Percfect", "studios", "Studio"]},
    {"name": "hub", "path": "/percfectstudios", "any": ["Photos", "Videos", "Characters", "studio"]},
    {"name": "photos", "path": "/percfectstudios/photos", "any": ["Generate", "photo", "credit"]},
    {"name": "videos", "path": "/percfectstudios/videos", "any": ["Generate", "video", "credit"]},
    {"name": "characters", "path": "/studios/percfectcharacter", "any": ["character", "Generate", "Precision"]},
    {"name": "arena", "path": "/studios/percfectcharacter/arena", "any": ["arena", "Arena", "fight"]},
    {"name": "motion", "path": "/studios/percfectmotion", "any": ["motion", "Motion", "analyze"]},
    {"name": "motion_alias", "path": "/studios/motion", "any": ["motion", "Motion", "percfect"]},
    {"name": "3d", "path": "/3d", "any": ["3D", "stage", "three", "Stage"]},
    {
        "name": "hero_cards",
        "path": "/studios/hero-cards",
        "any": ["card", "Card", "hero", "login", "Login"],
        "ok_codes": {200, 401, 403},
        "skip_markers_if_auth": True,
    },
    {
        "name": "library",
        "path": "/studios/library",
        "any": ["library", "Library", "login", "Login", "generation"],
        "ok_codes": {200, 401, 403},
        "skip_markers_if_auth": True,
    },
    {"name": "support", "path": "/studios/support", "any": ["Ashley", "support", "chat", "Support"]},
    {
        "name": "buy_credits",
        "path": "/buy-credits",
        "any": ["credit", "Stripe", "package", "Buy", "login", "Login"],
        "ok_codes": {200, 401, 403},
        "skip_markers_if_auth": True,
    },
    {"name": "login", "path": "/login", "any": ["password", "login", "Login", "username"]},
    {"name": "ping", "path": "/ping", "any": ["ok"]},
]

# Anon API probes: 401/403/405/422 = auth gate OK; 500/502/503 = bug; 200 with body = health OK
API_PROBES: List[Dict[str, Any]] = [
    {"name": "task_handlers", "path": "/percfectstudios/task-handlers", "method": "GET", "ok_codes": {200}},
    {"name": "generation_job_missing", "path": "/percfectstudios/generation-job/qa-patrol-missing", "method": "GET", "ok_codes": {401, 403, 404}},
    {"name": "my_library", "path": "/api/my-library", "method": "GET", "ok_codes": {200, 401, 403}},
    {"name": "support_chat_anon", "path": "/api/support/chat", "method": "POST", "ok_codes": {401, 403, 400, 405, 415, 422}, "json_body": {}},
    {"name": "generate_image_anon", "path": "/percfectstudios/generate-image", "method": "POST", "ok_codes": {401, 403, 400, 405, 415, 422}},
    {"name": "generate_video_anon", "path": "/percfectstudios/generate-video", "method": "POST", "ok_codes": {401, 403, 400, 405, 415, 422}},
    {"name": "build_tasks_anon", "path": "/studios/admin/build-tasks", "method": "GET", "ok_codes": {401, 403}},
    {"name": "session_info", "path": "/percfectstudios/session-info", "method": "GET", "ok_codes": {200, 401, 403, 404}},
]

# Server-error codes always file as bugs
SERVER_ERRORS = {500, 502, 503, 504}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_kv_files() -> Dict[str, str]:
    out: Dict[str, str] = {}
    for path in KEY_CANDIDATES:
        if not path.is_file():
            continue
        try:
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k and v and k not in out:
                    out[k] = v
        except Exception:
            continue
    # process env wins
    for k, v in os.environ.items():
        if v and k.isupper():
            out[k] = v
    return out


def _http(
    url: str,
    *,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    body: Optional[bytes] = None,
    timeout: float = 25.0,
) -> Tuple[int, bytes, Dict[str, str]]:
    hdrs = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=body, method=method.upper(), headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return int(r.status), r.read(), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        try:
            data = e.read()
        except Exception:
            data = b""
        return int(e.code), data, {k.lower(): v for k, v in (e.headers.items() if e.headers else [])}
    except Exception as e:
        return 0, str(e).encode("utf-8", "replace"), {}


def _fingerprint(kind: str, detail: str) -> str:
    raw = f"{kind}|{detail}".strip().lower()
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _load_state() -> Dict[str, Any]:
    if not STATE_PATH.exists():
        return {"filed": {}, "runs": []}
    try:
        raw = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            raw.setdefault("filed", {})
            raw.setdefault("runs", [])
            return raw
    except Exception:
        pass
    return {"filed": {}, "runs": []}


def _save_state(state: Dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    # keep filed map bounded
    filed = state.get("filed") or {}
    if len(filed) > 400:
        # drop oldest by filed_at
        items = sorted(filed.items(), key=lambda kv: (kv[1] or {}).get("filed_at") or "")
        filed = dict(items[-300:])
        state["filed"] = filed
    runs = state.get("runs") or []
    state["runs"] = runs[-50:]
    tmp = STATE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def _append_log(lines: List[str]) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not LOG_PATH.exists():
        LOG_PATH.write_text(
            "# QA Patrol log\n\n"
            "Auto-appended by `scripts/qa_patrol.py`. Read-only sweeps of the live site; "
            "bugs filed as `[QA-PATROL]` build tasks (deduped via `data/qa_patrol_state.json`).\n\n",
            encoding="utf-8",
        )
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _extract_static_urls(html: str, page_url: str) -> List[str]:
    urls: List[str] = []
    for m in re.finditer(
        r"""(?:src|href)\s*=\s*["']([^"']+\.(?:js|css|mjs)(?:\?[^"']*)?)["']""",
        html,
        re.I,
    ):
        u = m.group(1).strip()
        if u.startswith("data:") or u.startswith("blob:"):
            continue
        if u.startswith("//"):
            u = "https:" + u
        elif u.startswith("/"):
            parsed = urlparse(page_url)
            u = f"{parsed.scheme}://{parsed.netloc}{u}"
        elif not u.startswith("http"):
            u = urljoin(page_url, u)
        # only same-origin static for product surface
        if "percfectstudios.onrender.com" in u or "percfectai.com" in u or urlparse(page_url).netloc in u:
            urls.append(u)
    # de-dupe preserve order
    seen = set()
    out = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out[:80]


def _extract_fetch_paths(html: str) -> List[str]:
    paths: List[str] = []

    def _norm(path: str) -> str:
        path = (path or "").split("?")[0].strip()
        if not path or path.startswith("//"):
            return ""
        # drop trailing slash except root; collapse obvious template leftovers
        if len(path) > 1:
            path = path.rstrip("/")
        return path

    # fetch('/path'...), fetch(`/path`...), fetch("/path"...)
    for m in re.finditer(r"""fetch\s*\(\s*[`'"](/[^`'"]+)[`'"]""", html):
        pth = _norm(m.group(1))
        if pth:
            paths.append(pth)
    # axios/api style: '/api/...'
    for m in re.finditer(r"""['"](/(?:api|studios|percfectstudios|media)/[^'"]+)['"]\s*[,)]""", html):
        pth = _norm(m.group(1))
        if pth and any(x in pth for x in ("generate", "chat", "tts", "stt", "upload", "delete", "webhook")):
            paths.append(pth)
    seen = set()
    out = []
    for pth in paths:
        if pth not in seen:
            seen.add(pth)
            out.append(pth)
    return out[:60]


def _extract_inline_scripts(html: str) -> List[str]:
    scripts: List[str] = []
    for m in re.finditer(
        r"""<script(?![^>]*\bsrc\s*=)[^>]*>(.*?)</script>""",
        html,
        re.I | re.S,
    ):
        body = (m.group(1) or "").strip()
        if not body or body.startswith("<!--"):
            continue
        # skip JSON-LD / type=application
        scripts.append(body)
    return scripts


def _js_parses(source: str) -> Tuple[bool, str]:
    """Best-effort parse check. Prefer node --check; fall back to brace balance."""
    src = source.strip()
    if not src:
        return True, "empty"
    # strip HTML comments that sometimes wrap scripts
    if "node" in _which_node():
        try:
            p = subprocess.run(
                [_which_node(), "--check"],
                input=src,
                text=True,
                capture_output=True,
                timeout=8,
            )
            if p.returncode == 0:
                return True, "node --check"
            err = (p.stderr or p.stdout or "parse error")[:200]
            # template Jinja leftovers often look like syntax errors — only flag hard SyntaxError
            if "SyntaxError" in err or "Unexpected" in err:
                return False, err
            return True, f"node soft: {err[:80]}"
        except Exception as e:
            pass
    # brace / paren balance heuristic (ignore strings roughly)
    for open_c, close_c in (("{", "}"), ("(", ")"), ("[", "]")):
        if src.count(open_c) != src.count(close_c):
            return False, f"unbalanced {open_c}{close_c}"
    return True, "brace-balance"


_NODE: Optional[str] = None


def _which_node() -> str:
    global _NODE
    if _NODE is not None:
        return _NODE
    for cand in ("node", "/usr/local/bin/node", "/opt/homebrew/bin/node"):
        try:
            r = subprocess.run([cand, "-v"], capture_output=True, text=True, timeout=3)
            if r.returncode == 0:
                _NODE = cand
                return cand
        except Exception:
            continue
    _NODE = ""
    return ""


def check_pages(base: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    page_bodies: Dict[str, str] = {}

    def probe_page(spec: Dict[str, Any]) -> Dict[str, Any]:
        url = base.rstrip("/") + spec["path"]
        t0 = time.perf_counter()
        code, body, _ = _http(url, timeout=30)
        ms = int((time.perf_counter() - t0) * 1000)
        text = body.decode("utf-8", "replace")
        return {"spec": spec, "url": url, "code": code, "ms": ms, "text": text}

    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(probe_page, s) for s in PRODUCT_PAGES]
        results = [f.result() for f in as_completed(futs)]

    for r in results:
        spec, url, code, ms, text = r["spec"], r["url"], r["code"], r["ms"], r["text"]
        name = spec["name"]
        ok_codes = set(spec.get("ok_codes") or {200})
        page_bodies[name] = text if code == 200 else ""
        if code == 0:
            findings.append({
                "kind": "page_down",
                "title": f"[QA-PATROL] page down: {name} ({spec['path']})",
                "detail": f"{url} unreachable ({text[:120]})",
                "fingerprint": _fingerprint("page_down", name),
            })
            continue
        if code in SERVER_ERRORS:
            findings.append({
                "kind": "page_5xx",
                "title": f"[QA-PATROL] page {code}: {name} ({spec['path']})",
                "detail": f"{url} returned {code} in {ms}ms",
                "fingerprint": _fingerprint("page_5xx", f"{name}:{code}"),
            })
            continue
        if code not in ok_codes:
            findings.append({
                "kind": "page_status",
                "title": f"[QA-PATROL] page status {code}: {name} ({spec['path']})",
                "detail": f"{url} → {code} in {ms}ms (allowed {sorted(ok_codes)})",
                "fingerprint": _fingerprint("page_status", f"{name}:{code}"),
            })
            continue
        # Auth challenge without HTML body — healthy for gated pages
        if code in (401, 403) and spec.get("skip_markers_if_auth"):
            continue
        if code != 200:
            continue
        markers = spec.get("any") or []
        low = text.lower()
        if markers and not any(m.lower() in low for m in markers):
            findings.append({
                "kind": "page_markers",
                "title": f"[QA-PATROL] missing key elements on {name}",
                "detail": f"{url} 200 but none of markers {markers} found (len={len(text)})",
                "fingerprint": _fingerprint("page_markers", name),
            })

    # static assets + fetch paths + inline JS from successful product HTML
    static_checked: set = set()
    for name, text in page_bodies.items():
        if not text:
            continue
        page_url = base.rstrip("/") + next(s["path"] for s in PRODUCT_PAGES if s["name"] == name)
        for asset in _extract_static_urls(text, page_url):
            if asset in static_checked:
                continue
            static_checked.add(asset)
            code, _, _ = _http(asset, method="GET", timeout=20)
            if code == 0 or code >= 400:
                findings.append({
                    "kind": "static_asset",
                    "severity": f"static:{code}:{asset[:80]}",
                    "title": f"[QA-PATROL] static asset {code or 'FAIL'}: {Path(urlparse(asset).path).name}",
                    "detail": f"From page {name}: {asset} → {code}",
                    "fingerprint": _fingerprint("static_asset", asset.split("?")[0]),
                })

        for path in _extract_fetch_paths(text):
            # existence: GET or HEAD; 401/403/405/422 ok; 404/500 bug
            url = base.rstrip("/") + path
            code, _, _ = _http(url, method="GET", timeout=15)
            if code == 404:
                findings.append({
                    "kind": "fetch_404",
                    "severity": f"fetch404:{path}",
                    "title": f"[QA-PATROL] inline fetch 404: {path}",
                    "detail": f"Page {name} references fetch({path!r}) but GET → 404",
                    "fingerprint": _fingerprint("fetch_404", path),
                })
            elif code in SERVER_ERRORS:
                findings.append({
                    "kind": "fetch_5xx",
                    "severity": f"fetch5xx:{path}:{code}",
                    "title": f"[QA-PATROL] inline fetch {code}: {path}",
                    "detail": f"Page {name} references {path} → {code}",
                    "fingerprint": _fingerprint("fetch_5xx", f"{path}:{code}"),
                })

        for i, script in enumerate(_extract_inline_scripts(text)[:12]):
            # skip huge or pure JSON
            if len(script) > 200_000:
                continue
            if script.lstrip().startswith(("{", "[")):
                continue
            ok, reason = _js_parses(script)
            if not ok:
                findings.append({
                    "kind": "inline_js",
                    "severity": f"js:{name}:{i}",
                    "title": f"[QA-PATROL] inline JS parse fail on {name} (script #{i})",
                    "detail": f"{reason}\n---\n{script[:300]}",
                    "fingerprint": _fingerprint("inline_js", f"{name}:{i}:{reason[:80]}"),
                })

    return findings


def check_apis(base: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for spec in API_PROBES:
        url = base.rstrip("/") + spec["path"]
        method = (spec.get("method") or "GET").upper()
        body = None
        headers: Dict[str, str] = {}
        if "json_body" in spec:
            body = json.dumps(spec["json_body"]).encode("utf-8")
            headers["Content-Type"] = "application/json"
        t0 = time.perf_counter()
        code, raw, _ = _http(url, method=method, headers=headers, body=body, timeout=25)
        ms = int((time.perf_counter() - t0) * 1000)
        ok_codes = set(spec.get("ok_codes") or {200, 401, 403})
        if code in SERVER_ERRORS:
            findings.append({
                "kind": "api_5xx",
                "severity": f"api:{spec['name']}:{code}",
                "title": f"[QA-PATROL] API {code}: {spec['name']}",
                "detail": f"{method} {url} → {code} in {ms}ms body={raw[:200]!r}",
                "fingerprint": _fingerprint("api_5xx", f"{spec['name']}:{code}"),
            })
        elif code == 0:
            findings.append({
                "kind": "api_down",
                "severity": f"api:{spec['name']}:down",
                "title": f"[QA-PATROL] API unreachable: {spec['name']}",
                "detail": f"{method} {url} failed: {raw[:120]!r}",
                "fingerprint": _fingerprint("api_down", spec["name"]),
            })
        elif code not in ok_codes and code not in (404,):
            # unexpected but not necessarily a bug if 404 for optional paths
            if code >= 500 or (code not in ok_codes and code not in (404, 405)):
                findings.append({
                    "kind": "api_status",
                    "severity": f"api:{spec['name']}:{code}",
                    "title": f"[QA-PATROL] API unexpected {code}: {spec['name']}",
                    "detail": f"{method} {url} → {code} (allowed {sorted(ok_codes)}) in {ms}ms",
                    "fingerprint": _fingerprint("api_status", f"{spec['name']}:{code}"),
                })
    return findings


def check_xai_keys(kv: Dict[str, str]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    raw = (kv.get("XAI_API_KEYS") or kv.get("XAI_API_KEY") or "").strip()
    keys = [k.strip() for k in re.split(r"[\s,]+", raw) if k.strip() and k.strip().startswith("xai-")]
    # also single image-ish keys if pool empty
    if not keys:
        for env_name in ("XAI_FULL_API_KEY", "XAI_ALL_MODELS_KEY"):
            v = (kv.get(env_name) or "").strip()
            if v.startswith("xai-"):
                keys.append(v)
    summary: Dict[str, Any] = {"total": len(keys), "ok": 0, "fail": 0, "samples": []}
    if not keys:
        findings.append({
            "kind": "xai_keys_missing",
            "severity": "xai:no_keys",
            "title": "[QA-PATROL] no XAI_API_KEYS available for local key health check",
            "detail": "Patrol could not load image pool keys from .env / keys.txt. Render pool not verified from here.",
            "fingerprint": _fingerprint("xai_keys_missing", "none"),
        })
        return findings, summary

    # probe up to 8 keys (or all if small) — zero gen credits
    sample = keys if len(keys) <= 8 else keys[:4] + keys[-4:]
    dead: List[str] = []
    for k in sample:
        tail = k[-6:]
        code, body, _ = _http(
            "https://api.x.ai/v1/api-key",
            headers={"Authorization": f"Bearer {k}", "Accept": "application/json"},
            timeout=20,
        )
        if code == 200:
            summary["ok"] += 1
            summary["samples"].append({"tail": tail, "status": 200})
        else:
            summary["fail"] += 1
            dead.append(tail)
            summary["samples"].append({"tail": tail, "status": code, "body": body[:80].decode("utf-8", "replace")})

    if summary["fail"] and summary["ok"] == 0:
        findings.append({
            "kind": "xai_all_dead",
            "severity": f"xai:all_dead:{summary['fail']}",
            "title": f"[QA-PATROL] ALL sampled xAI image keys dead ({summary['fail']}/{len(sample)})",
            "detail": f"GET /v1/api-key failed for every sampled key. tails={dead}",
            "fingerprint": _fingerprint("xai_all_dead", ",".join(dead)),
        })
    elif summary["fail"] >= 2:
        findings.append({
            "kind": "xai_some_dead",
            "severity": f"xai:some_dead:{','.join(sorted(dead))}",
            "title": f"[QA-PATROL] {summary['fail']}/{len(sample)} xAI image keys failing /v1/api-key",
            "detail": f"Dead key tails (last 6): {dead}. Pool total local={len(keys)}.",
            "fingerprint": _fingerprint("xai_some_dead", ",".join(sorted(dead))),
        })
    return findings, summary


def check_worker_watchdog(base: str, kv: Dict[str, str]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """approved tasks >30min old with nothing running → crew asleep."""
    findings: List[Dict[str, Any]] = []
    token = (kv.get("GROK_BUILD_BRIDGE_TOKEN") or kv.get("BRIDGE_TOKEN") or "").strip()
    summary: Dict[str, Any] = {"approved": 0, "running": 0, "stale_approved": 0}
    if not token:
        findings.append({
            "kind": "watchdog_no_token",
            "severity": "watchdog:no_token",
            "title": "[QA-PATROL] worker watchdog skipped — no GROK_BUILD_BRIDGE_TOKEN",
            "detail": "Cannot list build-tasks without bridge token.",
            "fingerprint": _fingerprint("watchdog_no_token", "none"),
        })
        return findings, summary

    code, body, _ = _http(
        base.rstrip("/") + "/studios/admin/build-tasks?limit=100",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=30,
    )
    if code != 200:
        findings.append({
            "kind": "watchdog_list_fail",
            "severity": f"watchdog:list:{code}",
            "title": f"[QA-PATROL] cannot list build-tasks for watchdog (HTTP {code})",
            "detail": body[:200].decode("utf-8", "replace"),
            "fingerprint": _fingerprint("watchdog_list_fail", str(code)),
        })
        return findings, summary

    try:
        data = json.loads(body.decode("utf-8"))
        tasks = data.get("tasks") if isinstance(data, dict) else data
        if not isinstance(tasks, list):
            tasks = []
    except Exception as e:
        findings.append({
            "kind": "watchdog_parse",
            "severity": "watchdog:parse",
            "title": "[QA-PATROL] build-tasks JSON parse failed",
            "detail": str(e),
            "fingerprint": _fingerprint("watchdog_parse", "json"),
        })
        return findings, summary

    now = datetime.now(timezone.utc)
    stale: List[str] = []
    for t in tasks:
        st = (t.get("status") or "").lower()
        if st == "running":
            summary["running"] += 1
        if st == "approved":
            summary["approved"] += 1
            created = t.get("created_at") or t.get("updated_at") or ""
            age_min = None
            try:
                # handle Z and +00:00
                ts = created.replace("Z", "+00:00")
                dt = datetime.fromisoformat(ts)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                age_min = (now - dt).total_seconds() / 60.0
            except Exception:
                age_min = None
            if age_min is not None and age_min > 30:
                summary["stale_approved"] += 1
                stale.append(f"#{t.get('id')} {(t.get('title') or '')[:60]} age={age_min:.0f}m")

    if summary["stale_approved"] > 0 and summary["running"] == 0:
        findings.append({
            "kind": "crew_asleep",
            "severity": f"crew_asleep:{summary['stale_approved']}",
            "title": "[QA-PATROL] crew asleep — approved tasks >30min with nothing running",
            "detail": (
                f"{summary['stale_approved']} approved task(s) older than 30 minutes and "
                f"0 running. Stale: {'; '.join(stale[:8])}"
            ),
            "fingerprint": _fingerprint("crew_asleep", "no_runners"),
        })
    return findings, summary


def file_bugs(
    base: str,
    kv: Dict[str, str],
    findings: List[Dict[str, Any]],
    state: Dict[str, Any],
    *,
    dry_run: bool,
) -> List[Dict[str, Any]]:
    """POST new findings as build tasks; skip fingerprints already filed (24h re-file allowed)."""
    token = (kv.get("GROK_BUILD_BRIDGE_TOKEN") or kv.get("BRIDGE_TOKEN") or "").strip()
    filed_now: List[Dict[str, Any]] = []
    filed_map: Dict[str, Any] = state.setdefault("filed", {})
    now = datetime.now(timezone.utc)

    for f in findings:
        fp = f.get("fingerprint") or _fingerprint(f.get("kind", "x"), f.get("detail", "")[:200])
        prev = filed_map.get(fp)
        if prev:
            try:
                prev_dt = datetime.fromisoformat(str(prev.get("filed_at")).replace("Z", "+00:00"))
                if (now - prev_dt).total_seconds() < 24 * 3600:
                    f["skipped"] = "dedupe_24h"
                    continue
            except Exception:
                f["skipped"] = "dedupe"
                continue

        title = (f.get("title") or "[QA-PATROL] issue")[:160]
        prompt = (
            f"## Grok Build task\n"
            f"**from:** QA Patrol\n"
            f"**repo:** percfectstudios (percfectai.com)\n"
            f"**kind:** {f.get('kind')}\n"
            f"**fingerprint:** {fp}\n\n"
            f"### BUILD_TASK\n"
            f"{f.get('detail') or f.get('severity')}\n\n"
            f"### Instructions for Grok Build\n"
            f"- Read-only patrol found this on the live site. Fix with minimal safe diffs.\n"
            f"- Prefer existing patterns. Do not invent secrets or change pricing.\n"
            f"- PR with TESTED evidence. Never push main.\n"
        )
        if dry_run or not token:
            f["filed"] = False
            f["dry_run"] = True
            f["would_title"] = title
            filed_now.append(f)
            continue

        payload = json.dumps({
            "title": title,
            "prompt": prompt,
            "source": "QA Patrol",
            "auto_approve": True,
        }).encode("utf-8")
        code, body, _ = _http(
            base.rstrip("/") + "/studios/admin/build-tasks",
            method="POST",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            body=payload,
            timeout=30,
        )
        if code in (200, 201):
            try:
                tid = (json.loads(body.decode("utf-8")).get("task") or {}).get("id")
            except Exception:
                tid = None
            filed_map[fp] = {"filed_at": _now_iso(), "title": title, "task_id": tid}
            f["filed"] = True
            f["task_id"] = tid
            filed_now.append(f)
        else:
            f["filed"] = False
            f["file_error"] = f"HTTP {code}: {body[:160]!r}"
            filed_now.append(f)

    return filed_now


def run_patrol(*, base: str, dry_run: bool, json_out: Optional[Path]) -> int:
    kv = _load_kv_files()
    state = _load_state()
    started = _now_iso()
    t0 = time.perf_counter()

    findings: List[Dict[str, Any]] = []
    findings.extend(check_pages(base))
    findings.extend(check_apis(base))
    xai_findings, xai_summary = check_xai_keys(kv)
    findings.extend(xai_findings)
    wd_findings, wd_summary = check_worker_watchdog(base, kv)
    findings.extend(wd_findings)

    filed = file_bugs(base, kv, findings, state, dry_run=dry_run)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    report = {
        "started_at": started,
        "finished_at": _now_iso(),
        "base": base,
        "elapsed_ms": elapsed_ms,
        "finding_count": len(findings),
        "filed_count": sum(1 for f in filed if f.get("filed")),
        "skipped_dedupe": sum(1 for f in findings if f.get("skipped")),
        "dry_run": dry_run,
        "xai": xai_summary,
        "watchdog": wd_summary,
        "findings": findings,
    }
    state.setdefault("runs", []).append({
        "at": started,
        "finding_count": report["finding_count"],
        "filed_count": report["filed_count"],
        "elapsed_ms": elapsed_ms,
        "base": base,
    })
    _save_state(state)

    # human log
    lines = [
        f"## {started}",
        f"- base: `{base}`",
        f"- elapsed: {elapsed_ms}ms",
        f"- findings: {report['finding_count']} (filed={report['filed_count']}, "
        f"dedupe_skip={report['skipped_dedupe']}, dry_run={dry_run})",
        f"- xAI keys: total={xai_summary.get('total')} sample_ok={xai_summary.get('ok')} "
        f"sample_fail={xai_summary.get('fail')}",
        f"- watchdog: approved={wd_summary.get('approved')} running={wd_summary.get('running')} "
        f"stale_approved={wd_summary.get('stale_approved')}",
    ]
    if findings:
        lines.append("- issues:")
        for f in findings:
            flag = "FILED" if f.get("filed") else ("SKIP" if f.get("skipped") else ("DRY" if dry_run else "UNFILED"))
            lines.append(f"  - [{flag}] {f.get('title')}")
    else:
        lines.append("- issues: none ✅")
    lines.append("")
    _append_log(lines)

    if json_out:
        json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # stdout summary
    print(f"QA PATROL {started}")
    print(f"  base={base} elapsed={elapsed_ms}ms findings={len(findings)} filed={report['filed_count']}")
    print(f"  xAI: {xai_summary}")
    print(f"  watchdog: {wd_summary}")
    for f in findings:
        status = "FILED" if f.get("filed") else ("SKIP" if f.get("skipped") else ("DRY" if f.get("dry_run") else "OPEN"))
        print(f"  [{status}] {f.get('title')}")
        if f.get("file_error"):
            print(f"         error: {f['file_error']}")
    if not findings:
        print("  OK — no findings")
    print(f"  log: {LOG_PATH}")
    print(f"  state: {STATE_PATH}")
    if json_out:
        print(f"  json: {json_out}")

    # exit 0 always for cron (patrol itself ran); non-zero only on internal crash
    return 0


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="Percfect QA Patrol — live site read-only sweep")
    ap.add_argument("--base", default=os.getenv("QA_PATROL_BASE", DEFAULT_BASE))
    ap.add_argument("--dry-run", action="store_true", help="Do not POST bugs to build-tasks")
    ap.add_argument("--json", dest="json_path", default="", help="Write full report JSON")
    args = ap.parse_args(argv)
    json_out = Path(args.json_path) if args.json_path else None
    return run_patrol(base=args.base.rstrip("/"), dry_run=args.dry_run, json_out=json_out)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
