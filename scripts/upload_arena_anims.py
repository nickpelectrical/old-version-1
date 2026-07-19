#!/usr/bin/env python3
"""Upload 51 poyo animated GLBs to Supabase Storage bucket arena-anims.

Usage:
  python3 scripts/upload_arena_anims.py

Reads SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY / SUPABASE_KEY / sb_secret from
.env and HANDOFFS/keys.txt. Prefers service/secret key.
"""
from __future__ import annotations

import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    import urllib.error
    import urllib.request
except ImportError:
    print("urllib missing", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "static" / "motion-lab" / "animated"
BUCKET = "arena-anims"
PUBLIC_BASE = "https://biofeygmxomcpaxqkgfe.supabase.co/storage/v1/object/public/arena-anims"
DEFAULT_URL = "https://biofeygmxomcpaxqkgfe.supabase.co"

CHAR_RE = re.compile(r"^(poyo_[HIX])_(.+)\.glb$")


def load_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def resolve_credentials() -> tuple[str, str, str]:
    env = load_env_file(ROOT / ".env")
    env.update({k: v for k, v in os.environ.items() if k.startswith("SUPABASE")})

    url = (env.get("SUPABASE_URL") or DEFAULT_URL).rstrip("/")

    service = (
        env.get("SUPABASE_SERVICE_ROLE_KEY")
        or env.get("SUPABASE_SERVICE_KEY")
        or env.get("SERVICE_ROLE_KEY")
        or ""
    )
    anon = env.get("SUPABASE_KEY") or env.get("SUPABASE_ANON_KEY") or ""

    keys_txt = ROOT / "HANDOFFS" / "keys.txt"
    if keys_txt.is_file():
        text = keys_txt.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"sb_secret_[A-Za-z0-9_]+", text)
        if m and not service:
            service = m.group(0)
        m2 = re.search(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", text)
        if m2 and "service_role" in m2.group(0):
            service = service or m2.group(0)

    key = service or anon
    kind = "service" if service else ("anon" if anon else "none")
    if not key:
        print("ERROR: No Supabase key found in .env or HANDOFFS/keys.txt", file=sys.stderr)
        sys.exit(2)
    return url, key, kind


def http_json(method: str, url: str, key: str, body: dict | None = None, timeout: int = 60):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {key}",
            "apikey": key,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        return e.code, raw


def http_upload(url: str, key: str, file_path: Path, timeout: int = 180) -> tuple[int, str]:
    data = file_path.read_bytes()
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "apikey": key,
            "Content-Type": "model/gltf-binary",
            "x-upsert": "true",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def ensure_bucket(base: str, key: str) -> None:
    status, body = http_json("GET", f"{base}/storage/v1/bucket/{BUCKET}", key)
    if status == 200:
        print(f"Bucket {BUCKET} already exists")
        return
    status, body = http_json(
        "POST",
        f"{base}/storage/v1/bucket",
        key,
        {"id": BUCKET, "name": BUCKET, "public": True},
    )
    if status in (200, 201):
        print(f"Created public bucket {BUCKET}")
        return
    if "already exists" in body.lower() or status == 409:
        print(f"Bucket {BUCKET} exists (conflict)")
        return
    print(f"WARN create bucket HTTP {status}: {body[:300]}")


def parse_file(fn: str) -> tuple[str, str] | None:
    m = CHAR_RE.match(fn)
    if not m:
        return None
    return m.group(1), m.group(2)


def upload_one(base: str, key: str, path: Path) -> tuple[str, bool, str]:
    parsed = parse_file(path.name)
    if not parsed:
        return path.name, False, "skip: bad name"
    char_key, action = parsed
    dest = f"{char_key}/{action}.glb"
    url = f"{base}/storage/v1/object/{BUCKET}/{dest}"
    status, body = http_upload(url, key, path)
    ok = status in (200, 201)
    return dest, ok, f"HTTP {status} {body[:120]}"


def build_manifest() -> dict:
    chars: dict[str, dict[str, str]] = {}
    for path in sorted(SRC.glob("*.glb")):
        parsed = parse_file(path.name)
        if not parsed:
            continue
        char_key, action = parsed
        chars.setdefault(char_key, {})[action] = f"{PUBLIC_BASE}/{char_key}/{action}.glb"
    return {
        "bucket": BUCKET,
        "public_base": PUBLIC_BASE,
        "characters": chars,
    }


def verify_samples(key: str) -> None:
    samples = [
        f"{PUBLIC_BASE}/poyo_H/idle.glb",
        f"{PUBLIC_BASE}/poyo_H/walk_fwd.glb",
        f"{PUBLIC_BASE}/poyo_I/punch.glb",
        f"{PUBLIC_BASE}/poyo_X/ko.glb",
    ]
    print("\nVerify public URLs:")
    for u in samples:
        req = urllib.request.Request(u, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                print(f"  OK {resp.status} {u}")
        except urllib.error.HTTPError as e:
            try:
                req2 = urllib.request.Request(u, headers={"Range": "bytes=0-15"})
                with urllib.request.urlopen(req2, timeout=30) as resp:
                    print(f"  OK {resp.status} (range) {u}")
            except Exception as e2:
                print(f"  FAIL {e.code} {u} ({e2})")
        except Exception as e:
            print(f"  FAIL {u}: {e}")


def main() -> int:
    base, key, kind = resolve_credentials()
    print(f"Supabase URL: {base}")
    print(f"Key kind: {kind} (len={len(key)})")
    print(f"Source: {SRC}")

    if not SRC.is_dir():
        print(f"ERROR: missing {SRC}", file=sys.stderr)
        return 1

    files = sorted(SRC.glob("*.glb"))
    print(f"Found {len(files)} GLBs")
    if len(files) != 51:
        print(f"WARN: expected 51, got {len(files)}")

    ensure_bucket(base, key)

    ok_n = fail_n = 0
    failures: list[str] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(upload_one, base, key, p): p for p in files}
        for fut in as_completed(futs):
            dest, ok, msg = fut.result()
            if ok:
                ok_n += 1
                print(f"  OK  {dest}")
            else:
                fail_n += 1
                failures.append(f"{dest}: {msg}")
                print(f"  FAIL {dest}: {msg}")

    manifest = build_manifest()
    out_remote = SRC / "manifest_remote.json"
    out_supabase = SRC / "manifest_supabase.json"
    text = json.dumps(manifest, indent=2) + "\n"
    out_remote.write_text(text, encoding="utf-8")
    out_supabase.write_text(text, encoding="utf-8")
    print(f"\nWrote {out_remote}")
    print(f"Wrote {out_supabase}")

    verify_samples(key)

    print(f"\n=== RESULT: uploaded ok={ok_n} fail={fail_n} ===")
    if failures:
        print("Failures:")
        for f in failures:
            print(" ", f)
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
