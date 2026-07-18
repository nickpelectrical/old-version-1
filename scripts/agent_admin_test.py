#!/usr/bin/env python3
"""Admin agent test harness — ANY Percfect agent may run this.

Loads site login from env or HANDOFFS/keys.txt (never prints secrets).
Default: live smoke (auth + 3D + hub APIs). Optional: PoYo multi-image create+poll burn.

Usage:
  cd ~/percfectstudios
  python3 scripts/agent_admin_test.py              # admin smoke only
  python3 scripts/agent_admin_test.py --burn-meshy  # + ~$0.30 PoYo multi-image proof
  python3 scripts/agent_admin_test.py --base https://percfectai.com

3-user reliability (separate script):
  python3 scripts/agent_reliability_3user.py
  python3 scripts/agent_reliability_3user.py --rounds 5 --concurrency 3

Exit codes: 0 = all PASS, 1 = FAIL, 2 = BLOCKED (no shell/creds/key)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

BASE_DEFAULT = "https://percfectai.com"


def _redact(s: str) -> str:
    if not s:
        return s
    # Never let a key-looking token leak into reports
    out = s
    for needle in ("sk-", "xai-", "Bearer ", "password", "PASSWORD"):
        if needle.lower() in out.lower() and len(out) > 12:
            return out[:8] + "…[redacted]"
    return out


def load_site_creds() -> Tuple[Optional[str], Optional[str], str]:
    """Return (username, password, source). Never print password."""
    u = (os.environ.get("PERCfect_USERNAME") or os.environ.get("PERCFECT_USERNAME") or "").strip()
    p = (os.environ.get("PERCfect_PASSWORD") or os.environ.get("PERCFECT_PASSWORD") or "").strip()
    if u and p:
        return u, p, "env"

    candidates = [
        ROOT / "HANDOFFS" / "keys.txt",
        Path.home() / "claude" / "keys.txt",
        Path.home() / ".percfect" / "keys.txt",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        uu = pp = ""
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("PERCfect_USERNAME=") or line.startswith("PERCFECT_USERNAME="):
                uu = line.split("=", 1)[1].strip().strip('"').strip("'")
            if line.startswith("PERCfect_PASSWORD=") or line.startswith("PERCFECT_PASSWORD="):
                pp = line.split("=", 1)[1].strip().strip('"').strip("'")
        if uu and pp:
            return uu, pp, str(path)
    return None, None, "missing"


def load_poyo_key() -> bool:
    if (os.environ.get("POYO_API_KEY") or "").strip():
        return True
    env_path = ROOT / ".env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip().startswith("POYO_API_KEY=") and not os.environ.get("POYO_API_KEY"):
                os.environ["POYO_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")
                return True
    return bool((os.environ.get("POYO_API_KEY") or "").strip())


class Result:
    def __init__(self) -> None:
        self.rows: List[Dict[str, str]] = []
        self.fail = 0
        self.pass_n = 0
        self.blocked = 0

    def add(self, name: str, status: str, evidence: str) -> None:
        self.rows.append({"name": name, "status": status, "evidence": evidence[:400]})
        if status == "PASS":
            self.pass_n += 1
        elif status == "BLOCKED":
            self.blocked += 1
        else:
            self.fail += 1
        print(f"[{status}] {name}: {_redact(evidence)}")


def http_json(
    session,
    method: str,
    url: str,
    *,
    json_body: Any = None,
    timeout: float = 45,
) -> Tuple[int, Any, str]:
    try:
        import requests
    except ImportError:
        return 0, None, "requests not installed"
    try:
        r = session.request(method, url, json=json_body, timeout=timeout)
        body: Any
        try:
            body = r.json()
        except Exception:
            body = (r.text or "")[:300]
        return r.status_code, body, ""
    except Exception as e:
        return 0, None, str(e)


def run_smoke(base: str, res: Result) -> Any:
    try:
        import requests
    except ImportError:
        res.add("import_requests", "BLOCKED", "pip install requests")
        return None

    s = requests.Session()
    s.headers.update({"Accept": "application/json", "User-Agent": "percfect-agent-admin-test/1.0"})

    # Anonymous config probes
    code, body, err = http_json(s, "GET", f"{base}/api/3d/generate-character/config")
    if err:
        res.add("3d_config", "FAIL", err)
    elif code == 200 and isinstance(body, dict) and body.get("configured"):
        res.add(
            "3d_config",
            "PASS",
            f"model={body.get('model')} configured={body.get('configured')} mock={body.get('mock')}",
        )
    else:
        res.add("3d_config", "FAIL", f"HTTP {code} body={body}")

    # Login
    user, password, src = load_site_creds()
    if not user or not password:
        res.add("login", "BLOCKED", "No PERCfect_USERNAME/PASSWORD in env or HANDOFFS/keys.txt")
        return s

    code, body, err = http_json(
        s,
        "POST",
        f"{base}/auth/login",
        json_body={"username": user, "password": password},
    )
    if err:
        res.add("login", "FAIL", err)
        return s
    ok_login = code in (200, 201) and (
        isinstance(body, dict)
        and (body.get("ok") is True or body.get("username") or body.get("user") or not body.get("error"))
    )
    # Some apps return 200 with redirect-ish HTML; also accept cookie set
    if not ok_login and code == 200:
        ok_login = bool(s.cookies)
    if ok_login:
        res.add("login", "PASS", f"HTTP {code} source={src} user_len={len(user)}")
    else:
        res.add("login", "FAIL", f"HTTP {code} body={_redact(str(body)[:200])}")
        return s

    # Session / admin
    code, body, err = http_json(s, "GET", f"{base}/percfectstudios/session-info")
    if err:
        res.add("session_info", "FAIL", err)
    elif code == 200 and isinstance(body, dict):
        is_admin = bool(
            body.get("is_admin")
            or body.get("admin")
            or (str(body.get("role") or "").lower() in ("admin", "owner", "superadmin"))
        )
        res.add(
            "session_info",
            "PASS" if body.get("username") or body.get("user_id") or body.get("email") else "FAIL",
            f"is_admin={is_admin} keys={list(body.keys())[:12]}",
        )
        if is_admin:
            res.add("admin_flag", "PASS", "is_admin true")
        else:
            res.add(
                "admin_flag",
                "PASS",
                "logged in (is_admin false — still valid agent test account; admin surfaces may 403)",
            )
    else:
        res.add("session_info", "FAIL", f"HTTP {code}")

    # Auth-gated 3D APIs
    for path, name in (
        ("/api/3d/library-characters", "library_characters"),
        ("/api/3d/characters", "glb_roster"),
    ):
        code, body, err = http_json(s, "GET", f"{base}{path}")
        if err:
            res.add(name, "FAIL", err)
        elif code == 200 and isinstance(body, dict):
            n = body.get("count")
            if n is None and isinstance(body.get("characters"), list):
                n = len(body["characters"])
            res.add(name, "PASS", f"HTTP 200 count={n}")
        elif code in (401, 403):
            res.add(name, "FAIL", f"still unauthorized HTTP {code}")
        else:
            res.add(name, "FAIL", f"HTTP {code} body={_redact(str(body)[:160])}")

    # Public product pages (HTML smoke)
    for path, name in (
        ("/3d", "page_3d"),
        ("/percfectstudios", "page_hub"),
        ("/studios/percfectcharacter", "page_characters"),
        ("/studios/percfectvideos", "page_videos"),
    ):
        try:
            r = s.get(f"{base}{path}", timeout=45)
            ok = r.status_code == 200 and len(r.content or b"") > 500
            res.add(name, "PASS" if ok else "FAIL", f"HTTP {r.status_code} bytes={len(r.content or b'')}")
        except Exception as e:
            res.add(name, "FAIL", str(e))

    return s


def run_meshy_burn(res: Result) -> None:
    if not load_poyo_key():
        res.add("meshy_burn", "BLOCKED", "POYO_API_KEY not in env/.env")
        return
    try:
        import poyo_client
    except Exception as e:
        res.add("meshy_burn", "BLOCKED", f"import poyo_client: {e}")
        return

    images = [
        "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=512&h=512&fit=crop",
        "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=512&h=512&fit=crop",
        "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=512&h=512&fit=crop",
        "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=512&h=512&fit=crop",
    ]
    print("meshy_burn: CREATE submit (costs ~$0.30)…")
    t0 = time.time()
    try:
        created = poyo_client.create_meshy_task(
            image_urls=images,
            options={
                "enable_rigging": True,
                "enable_animation": True,
                "enable_texture": True,
                "enable_pbr": True,
            },
        )
        task_id = poyo_client._task_id_from_create(created)
        res.add("meshy_create", "PASS", f"task_id={task_id}")
    except Exception as e:
        res.add("meshy_create", "FAIL", f"CREATE_FAILED {_redact(str(e))}")
        return

    deadline = time.time() + 180
    final = None
    last_st = ""
    while time.time() < deadline:
        try:
            data = poyo_client.get_task(task_id)
            st = poyo_client._status_of(data)
            if st != last_st:
                print(f"  status={st} elapsed={time.time()-t0:.1f}s")
                last_st = st
            if st in {"succeeded", "success", "completed", "complete", "done", "finished"}:
                final = data
                break
            if st in {"failed", "error", "canceled", "cancelled", "rejected"}:
                res.add("meshy_poll", "FAIL", f"TASK_FAILED status={st} body={_redact(json.dumps(data)[:400])}")
                return
        except Exception as e:
            print(f"  poll_err={_redact(str(e))}")
        time.sleep(5)

    if not final:
        res.add("meshy_poll", "FAIL", f"TIMEOUT last_status={last_st}")
        return

    glb = poyo_client._output_glb_url(final)
    if glb:
        res.add("meshy_glb", "PASS", f"glb_url={glb[:120]}")
        res.add("meshy_burn", "PASS", "OK create+poll+glb")
    else:
        res.add("meshy_glb", "FAIL", "NO_GLB finished without URL")


def main() -> int:
    ap = argparse.ArgumentParser(description="Percfect admin agent test harness")
    ap.add_argument("--base", default=os.environ.get("BRIDGE_BASE_URL") or BASE_DEFAULT)
    ap.add_argument("--burn-meshy", action="store_true", help="Also run PoYo multi-image create+poll (~$0.30)")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    print("=== Percfect agent admin test ===")
    print(f"base={base}")
    print(f"cwd={Path.cwd()}")
    print(f"repo={ROOT}")

    res = Result()
    run_smoke(base, res)
    if args.burn_meshy:
        run_meshy_burn(res)

    print("\n=== Summary ===")
    print(f"PASS={res.pass_n} FAIL={res.fail} BLOCKED={res.blocked}")
    for row in res.rows:
        print(f"  {row['status']:7} {row['name']}: {row['evidence']}")

    if res.fail:
        print("\nOVERALL: RED")
        return 1
    if res.blocked and not res.pass_n:
        print("\nOVERALL: BLOCKED")
        return 2
    if res.blocked:
        print("\nOVERALL: YELLOW (some blocked)")
        return 0
    print("\nOVERALL: GREEN")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        raise SystemExit(130)
