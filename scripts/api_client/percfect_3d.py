#!/usr/bin/env python3
"""
Percfect 3D: turn four character shots into a 3D model (.glb).

Setup (once):
    pip install requests
    Paste your API key below (Percfect → Re-Up → API Keys).

Usage — pick one:
    python percfect_3d.py percfect_out                 # the folder percfect_character.py made
    python percfect_3d.py --job <job id>               # a character you made with the API
    python percfect_3d.py --front f.png --left l.png --back b.png --right r.png   # your own shots

Only --front is required; left/back/right make a better model.
Shots should be one character on a plain background: front, its left side
(facing left), back, its right side (facing right).
"""

# ▼▼▼ PASTE YOUR PERCFECT API KEY HERE ▼▼▼
API_KEY = ""
# ▲▲▲ (or set the PERCFECT_API_KEY environment variable) ▲▲▲

import argparse
import getpass
import mimetypes
import os
import sys
import time

import requests

BASE_URL = os.environ.get("PERCFECT_API_URL", "https://percfectai.com")
POLL_SECONDS = 5
TIMEOUT_SECONDS = 1200
VIEWS = ("front", "left", "back", "right")


def fail(msg, resp=None):
    print(f"\n[ERROR] {msg}")
    if resp is not None:
        try:
            print(f"  {resp.status_code}: {resp.json().get('error', resp.text[:500])}")
        except ValueError:
            print(f"  {resp.status_code}: {resp.text[:500]}")
    sys.exit(1)


def api_key():
    key = (API_KEY or os.environ.get("PERCFECT_API_KEY") or "").strip()
    return key or getpass.getpass("Paste your Percfect API key: ").strip()


def start(headers, job_id=None, shots=None, graceful=False):
    """Start a 3D model from a finished API character, or from {view: path}.
    graceful=True: if 3D isn't switched on yet, print a note and return None
    instead of exiting (used by the full character pipeline)."""
    if job_id:
        r = requests.post(f"{BASE_URL}/api/v1/3d", headers=headers,
                          data={"job_id": job_id}, timeout=120)
    else:
        files, handles = {}, []
        for v, path in shots.items():
            mime = mimetypes.guess_type(path)[0] or ""
            if mime not in ("image/png", "image/jpeg", "image/webp"):
                fail(f"{path} must be PNG, JPEG, or WEBP")
            fh = open(path, "rb")
            handles.append(fh)
            files[v] = (os.path.basename(path), fh, mime)
        try:
            r = requests.post(f"{BASE_URL}/api/v1/3d", headers=headers, files=files, timeout=300)
        finally:
            for fh in handles:
                fh.close()
    if r.status_code == 503 and graceful:
        try:
            print("  (3D model: " + (r.json().get("error") or "coming soon") + ")")
        except ValueError:
            print("  (3D model: coming soon)")
        return None
    if r.status_code != 202:
        fail("could not start the 3D model", r)
    job = r.json()
    print(f"  {job.get('model', 'Percfect')} · 3D job {job['job_id']} started ({job['credits_charged']} credits)")
    return job["job_id"]


def wait(job_id, headers):
    start_t = time.time()
    while True:
        if time.time() - start_t > TIMEOUT_SECONDS:
            fail("timed out")
        try:
            r = requests.get(f"{BASE_URL}/api/v1/3d/{job_id}", headers=headers, timeout=60)
        except requests.RequestException:
            time.sleep(POLL_SECONDS)  # slow answer or network blip: just ask again
            continue
        if r.status_code >= 500:
            time.sleep(POLL_SECONDS)
            continue
        if not r.ok:
            fail("status check failed", r)
        data = r.json()
        print(f"  status: {data['status']}   ", end="\r")
        if data["status"] == "success":
            print()
            return data
        if data["status"] == "failed":
            print()
            fail(f"3D model failed (credits refunded): {data.get('error')}")
        time.sleep(POLL_SECONDS)


def make_3d(headers, out, job_id=None, shots=None, graceful=False):
    """Shared with the character scripts' full pipeline."""
    print("Building your 3D model (this takes a few minutes)...")
    jid = start(headers, job_id=job_id, shots=shots, graceful=graceful)
    if jid is None:
        return None
    data = wait(jid, headers)
    path = os.path.join(out, "character.glb")
    os.makedirs(out, exist_ok=True)
    r = requests.get(data["outputs"]["glb"], timeout=600)
    if not r.ok:
        fail("GLB download failed", r)
    with open(path, "wb") as f:
        f.write(r.content)
    print(f"\nDone -> {os.path.abspath(path)}")
    return path


def main():
    ap = argparse.ArgumentParser(description="Four character shots -> Percfect 3D model (.glb)")
    ap.add_argument("folder", nargs="?", help="folder with front.png, left.png, back.png, right.png")
    ap.add_argument("--job", help="job id of a character you made with the Percfect API")
    for v in VIEWS:
        ap.add_argument(f"--{v}", help=f"{v} shot image")
    ap.add_argument("--out", default=None, help="where to save character.glb")
    args = ap.parse_args()

    headers = {"Authorization": f"Bearer {api_key()}"}
    if args.job:
        make_3d(headers, args.out or "percfect_out", job_id=args.job)
        return

    shots = {v: getattr(args, v) for v in VIEWS if getattr(args, v)}
    if args.folder:
        for v in VIEWS:
            if v in shots:
                continue
            for ext in (".png", ".jpg", ".jpeg", ".webp"):
                p = os.path.join(args.folder, v + ext)
                if os.path.isfile(p):
                    shots[v] = p
                    break
    if "front" not in shots:
        ap.error("need a front shot: give a folder, --job, or --front")
    for v, p in shots.items():
        if not os.path.isfile(p):
            fail(f"file not found: {p}")
    print("Using: " + ", ".join(f"{v}={os.path.basename(p)}" for v, p in shots.items()))
    make_3d(headers, args.out or args.folder or ".", shots=shots)


if __name__ == "__main__":
    main()
