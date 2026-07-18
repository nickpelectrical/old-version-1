#!/usr/bin/env python3
"""3-user concurrent reliability test — ANY Percfect agent may run.

Simulates three separate users (three independent HTTP sessions) hitting live
product endpoints in parallel. Measures pass rate + latency. Never prints secrets.

Credential slots (any one set works):
  PERCfect_USERNAME / PERCfect_PASSWORD          → shared by all 3 if no slots
  PERCfect_USERNAME_1..3 / PERCfect_PASSWORD_1..3
  Same keys in HANDOFFS/keys.txt or ~/claude/keys.txt

Usage:
  cd ~/percfectstudios
  python3 scripts/agent_reliability_3user.py
  python3 scripts/agent_reliability_3user.py --rounds 5 --base https://percfectai.com
  python3 scripts/agent_reliability_3user.py --users 3 --concurrency 3

Exit: 0 GREEN (≥95% ok), 1 RED (<80% ok or hard fail), 2 YELLOW/BLOCKED
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
BASE_DEFAULT = "https://percfectai.com"


def _redact(s: str) -> str:
    if not s:
        return s
    low = s.lower()
    if any(x in low for x in ("sk-", "xai-", "password", "bearer ")):
        return s[:8] + "…[redacted]"
    return s


def _parse_keys_file(path: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not path.is_file():
        return out
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k.startswith("PERCfect_") or k.startswith("PERCFECT_"):
            out[k] = v
    return out


def load_user_slots(n: int = 3) -> Tuple[List[Tuple[str, str, str]], str]:
    """Return list of (label, username, password) up to n, plus source note.

    Prefer distinct USER_1..n slots; else one primary credential for all slots
    (still three separate sessions — concurrent reliability, not multi-tenant isolation).
    """
    merged: Dict[str, str] = {}
    # env first
    for k, v in os.environ.items():
        if k.startswith("PERCfect_") or k.startswith("PERCFECT_"):
            merged[k] = v.strip()

    sources = []
    for path in (
        ROOT / "HANDOFFS" / "keys.txt",
        Path.home() / "claude" / "keys.txt",
        Path.home() / ".percfect" / "keys.txt",
    ):
        file_kv = _parse_keys_file(path)
        if file_kv:
            for k, v in file_kv.items():
                merged.setdefault(k, v)
            sources.append(str(path))

    slots: List[Tuple[str, str, str]] = []
    for i in range(1, n + 1):
        u = (
            merged.get(f"PERCfect_USERNAME_{i}")
            or merged.get(f"PERCFECT_USERNAME_{i}")
            or merged.get(f"PERCfect_USER_{i}")
            or ""
        ).strip()
        p = (
            merged.get(f"PERCfect_PASSWORD_{i}")
            or merged.get(f"PERCFECT_PASSWORD_{i}")
            or merged.get(f"PERCfect_PASS_{i}")
            or ""
        ).strip()
        if u and p:
            slots.append((f"user{i}", u, p))

    primary_u = (merged.get("PERCfect_USERNAME") or merged.get("PERCFECT_USERNAME") or "").strip()
    primary_p = (merged.get("PERCfect_PASSWORD") or merged.get("PERCFECT_PASSWORD") or "").strip()

    if len(slots) >= n:
        return slots[:n], "+".join(sources) or "env"

    if primary_u and primary_p:
        # Fill remaining slots with primary (distinct sessions, same account)
        while len(slots) < n:
            idx = len(slots) + 1
            slots.append((f"user{idx}_shared", primary_u, primary_p))
        mode = "distinct" if len({s[1] for s in slots}) > 1 else "shared_account_3_sessions"
        return slots[:n], f"{'+'.join(sources) or 'env'} ({mode})"

    return [], "missing"


@dataclass
class ProbeResult:
    user: str
    name: str
    ok: bool
    ms: float
    detail: str


@dataclass
class UserReport:
    label: str
    login_ok: bool = False
    probes: List[ProbeResult] = field(default_factory=list)
    error: str = ""


def _timed_get(session, url: str, timeout: float = 45) -> Tuple[bool, float, str]:
    t0 = time.perf_counter()
    try:
        r = session.get(url, timeout=timeout)
        ms = (time.perf_counter() - t0) * 1000
        ok = 200 <= r.status_code < 400 and len(r.content or b"") > 0
        # Auth endpoints may return 401 without cookie — caller decides
        return ok, ms, f"HTTP {r.status_code} bytes={len(r.content or b'')}"
    except Exception as e:
        ms = (time.perf_counter() - t0) * 1000
        return False, ms, _redact(str(e))


def _timed_get_json_auth(session, url: str, timeout: float = 45) -> Tuple[bool, float, str]:
    t0 = time.perf_counter()
    try:
        r = session.get(url, timeout=timeout, headers={"Accept": "application/json"})
        ms = (time.perf_counter() - t0) * 1000
        if r.status_code in (401, 403):
            return False, ms, f"HTTP {r.status_code} unauthorized"
        if r.status_code != 200:
            return False, ms, f"HTTP {r.status_code}"
        try:
            body = r.json()
        except Exception:
            return False, ms, "non-JSON 200"
        # library / characters envelopes
        if isinstance(body, dict) and body.get("error") and body.get("login_required"):
            return False, ms, f"login_required error={body.get('error')}"
        n = body.get("count")
        if n is None and isinstance(body.get("characters"), list):
            n = len(body["characters"])
        return True, ms, f"HTTP 200 count={n}"
    except Exception as e:
        ms = (time.perf_counter() - t0) * 1000
        return False, ms, _redact(str(e))


def run_one_user(
    base: str,
    label: str,
    username: str,
    password: str,
    rounds: int,
) -> UserReport:
    import requests

    rep = UserReport(label=label)
    s = requests.Session()
    s.headers.update(
        {
            "Accept": "application/json, text/html",
            "User-Agent": f"percfect-reliability-3user/{label}",
        }
    )

    # Login
    t0 = time.perf_counter()
    try:
        r = s.post(
            f"{base}/auth/login",
            json={"username": username, "password": password},
            timeout=40,
        )
        ms = (time.perf_counter() - t0) * 1000
        body: Any
        try:
            body = r.json()
        except Exception:
            body = {}
        ok = r.status_code in (200, 201) and (
            bool(s.cookies)
            or (isinstance(body, dict) and not body.get("error"))
            or r.ok
        )
        rep.login_ok = ok
        rep.probes.append(
            ProbeResult(
                user=label,
                name="login",
                ok=ok,
                ms=ms,
                detail=f"HTTP {r.status_code} cookies={len(s.cookies)} user_len={len(username)}",
            )
        )
        if not ok:
            rep.error = f"login failed HTTP {r.status_code}"
            return rep
    except Exception as e:
        rep.error = _redact(str(e))
        rep.probes.append(
            ProbeResult(user=label, name="login", ok=False, ms=0, detail=rep.error)
        )
        return rep

    # Round-robin probes (each round = concurrent reliability under load when all users run)
    public_pages = [
        ("page_3d", "/3d"),
        ("page_hub", "/percfectstudios"),
        ("page_characters", "/studios/percfectcharacter"),
        ("page_videos", "/studios/percfectvideos"),
        ("page_photos", "/studios/percfectphotos"),
    ]
    auth_apis = [
        ("session_info", "/percfectstudios/session-info"),
        ("api_3d_library", "/api/3d/library-characters"),
        ("api_3d_roster", "/api/3d/characters"),
        ("api_3d_config", "/api/3d/generate-character/config"),
    ]

    for rnd in range(1, rounds + 1):
        for name, path in public_pages:
            ok, ms, detail = _timed_get(s, f"{base}{path}")
            # pages: need 200
            if "HTTP 200" not in detail and not ok:
                pass
            # tighten: 200 only for pages
            page_ok = detail.startswith("HTTP 200")
            rep.probes.append(
                ProbeResult(
                    user=label,
                    name=f"r{rnd}_{name}",
                    ok=page_ok,
                    ms=ms,
                    detail=detail,
                )
            )
        for name, path in auth_apis:
            if name == "api_3d_config":
                ok, ms, detail = _timed_get(s, f"{base}{path}")
                # config is public; 200 + body
                page_ok = detail.startswith("HTTP 200")
            else:
                page_ok, ms, detail = _timed_get_json_auth(s, f"{base}{path}")
            rep.probes.append(
                ProbeResult(
                    user=label,
                    name=f"r{rnd}_{name}",
                    ok=page_ok,
                    ms=ms,
                    detail=detail,
                )
            )

    return rep


def pct(values: List[float], p: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


def main() -> int:
    ap = argparse.ArgumentParser(description="3-user concurrent reliability test")
    ap.add_argument("--base", default=os.environ.get("BRIDGE_BASE_URL") or BASE_DEFAULT)
    ap.add_argument("--users", type=int, default=3, help="Number of simulated users (default 3)")
    ap.add_argument("--rounds", type=int, default=3, help="Probe rounds per user (default 3)")
    ap.add_argument(
        "--concurrency",
        type=int,
        default=3,
        help="Max parallel users (default 3 = all at once)",
    )
    args = ap.parse_args()
    base = args.base.rstrip("/")
    n_users = max(1, min(10, args.users))
    rounds = max(1, min(20, args.rounds))
    conc = max(1, min(n_users, args.concurrency))

    print("=== Percfect 3-user reliability test ===")
    print(f"base={base} users={n_users} rounds={rounds} concurrency={conc}")

    try:
        import requests  # noqa: F401
    except ImportError:
        print("BLOCKED: pip install requests")
        return 2

    slots, src = load_user_slots(n_users)
    if not slots:
        print("BLOCKED: no PERCfect_USERNAME/PASSWORD in env or HANDOFFS/keys.txt")
        print("Optional distinct: PERCfect_USERNAME_1..3 / PERCfect_PASSWORD_1..3")
        return 2

    print(f"creds_source={src} slots={len(slots)} labels={[s[0] for s in slots]}")
    print("(passwords never printed)")

    t_wall0 = time.perf_counter()
    reports: List[UserReport] = []

    def _job(slot: Tuple[str, str, str]) -> UserReport:
        label, u, p = slot
        return run_one_user(base, label, u, p, rounds)

    with ThreadPoolExecutor(max_workers=conc) as pool:
        futs = {pool.submit(_job, slot): slot[0] for slot in slots}
        for fut in as_completed(futs):
            label = futs[fut]
            try:
                rep = fut.result()
            except Exception as e:
                rep = UserReport(label=label, error=_redact(str(e)))
                rep.probes.append(
                    ProbeResult(user=label, name="crash", ok=False, ms=0, detail=rep.error)
                )
            reports.append(rep)
            status = "LOGIN_OK" if rep.login_ok else "LOGIN_FAIL"
            print(f"  finished {label}: {status} probes={len(rep.probes)} err={rep.error or '-'}")

    wall_ms = (time.perf_counter() - t_wall0) * 1000

    # Aggregate
    all_probes = [p for r in reports for p in r.probes]
    ok_n = sum(1 for p in all_probes if p.ok)
    fail_n = len(all_probes) - ok_n
    rate = (100.0 * ok_n / len(all_probes)) if all_probes else 0.0
    lats = [p.ms for p in all_probes if p.ms > 0]
    login_ok_n = sum(1 for r in reports if r.login_ok)

    print("\n=== Per-user ===")
    for r in sorted(reports, key=lambda x: x.label):
        po = sum(1 for p in r.probes if p.ok)
        pf = len(r.probes) - po
        ums = [p.ms for p in r.probes if p.ms > 0]
        med = statistics.median(ums) if ums else 0
        print(
            f"  {r.label:16} login={'Y' if r.login_ok else 'N'} "
            f"ok={po} fail={pf} median_ms={med:.0f} {r.error}"
        )

    print("\n=== Failures (if any) ===")
    fails = [p for p in all_probes if not p.ok]
    if not fails:
        print("  (none)")
    else:
        for p in fails[:40]:
            print(f"  {p.user} {p.name}: {p.detail} ({p.ms:.0f}ms)")
        if len(fails) > 40:
            print(f"  … +{len(fails)-40} more")

    print("\n=== Summary ===")
    print(f"wall_ms={wall_ms:.0f}")
    print(f"users_login_ok={login_ok_n}/{len(reports)}")
    print(f"probes_ok={ok_n} fail={fail_n} rate={rate:.1f}%")
    if lats:
        print(
            f"latency_ms p50={pct(lats,50):.0f} p95={pct(lats,95):.0f} "
            f"max={max(lats):.0f} mean={statistics.mean(lats):.0f}"
        )

    # Reliability thresholds
    if login_ok_n < len(reports):
        print("\nOVERALL: RED (not all users logged in)")
        return 1
    if rate >= 95.0:
        print("\nOVERALL: GREEN (reliable under 3-user load)")
        return 0
    if rate >= 80.0:
        print("\nOVERALL: YELLOW (partial reliability)")
        return 2
    print("\nOVERALL: RED (unreliable)")
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        raise SystemExit(130)
