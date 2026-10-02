#!/usr/bin/env python3
"""
Percfect character, FAST: one picture (or a description) in, 3D-ready shots out.
No questions asked: front, left, back, right on white + the 360 spin.

Setup (once):
    pip install requests pillow
    Paste your API key below (Percfect → Re-Up → API Keys).

Usage:
    python percfect_character.py me.jpg
    python percfect_character.py "a pirate princess in a red coat"
    python percfect_character.py me.jpg --tripo     # then send the 4 shots to Tripo -> GLB
"""

# ▼▼▼ PASTE YOUR PERCFECT API KEY HERE ▼▼▼
API_KEY = ""
# ▲▲▲ (or set the PERCFECT_API_KEY environment variable) ▲▲▲

import argparse
import getpass
import mimetypes
import os
import subprocess
import sys
import time

import requests

BASE_URL = os.environ.get("PERCFECT_API_URL", "https://percfectai.com")
POLL_SECONDS = 4
TIMEOUT_SECONDS = 900
VIEWS = ["front", "left", "back", "right"]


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


def save(url, path):
    r = requests.get(url, timeout=300)
    if not r.ok:
        fail(f"download failed: {url}", r)
    data = r.content
    if path.endswith(".png") and not data.startswith(b"\x89PNG"):
        # Shots come back as JPEG; Tripo is told these are PNGs, so make them real PNGs.
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.open(BytesIO(data)).convert("RGB").save(buf, format="PNG")
        data = buf.getvalue()
    with open(path, "wb") as f:
        f.write(data)
    print(f"  saved {path}")


def start(source, headers, preview=False):
    """source = image path, or a description if it isn't a file."""
    form = {"include_360": "true", "preview": str(preview).lower()}
    if os.path.isfile(source):
        mime = mimetypes.guess_type(source)[0] or ""
        if mime not in ("image/png", "image/jpeg", "image/webp"):
            fail("image must be PNG, JPEG, or WEBP")
        with open(source, "rb") as f:
            r = requests.post(f"{BASE_URL}/api/v1/characters", headers=headers,
                              files={"image": (os.path.basename(source), f, mime)},
                              data=form, timeout=120)
    else:
        r = requests.post(f"{BASE_URL}/api/v1/characters", headers=headers,
                          data={**form, "prompt": source}, timeout=120)
    if r.status_code != 202:
        fail("could not start the character", r)
    job = r.json()
    print(f"  job {job['job_id']} started ({job['credits_charged']} credits)")
    return job["job_id"]


def wait(job_id, headers, until=("success",)):
    """Poll until the job reaches a status in `until` (or fails)."""
    start_t = time.time()
    while True:
        if time.time() - start_t > TIMEOUT_SECONDS:
            fail("timed out")
        try:
            r = requests.get(f"{BASE_URL}/api/v1/characters/{job_id}", headers=headers, timeout=60)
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
        if data["status"] in until:
            print()
            return data
        if data["status"] == "failed":
            print()
            fail(f"generation failed (credits refunded): {data.get('error')}")
        time.sleep(POLL_SECONDS)


def download_all(data, out):
    os.makedirs(out, exist_ok=True)
    outs = data["outputs"]
    paths = {}
    for v in VIEWS:
        paths[v] = os.path.join(out, f"{v}.png")
        save(outs[v], paths[v])
    if outs.get("spin_360"):
        save(outs["spin_360"], os.path.join(out, "spin_360.mp4"))
    print(f"\nDone -> {os.path.abspath(out)}")
    return paths


def to_tripo(paths, out):
    print("\nHanding the four shots to Tripo...")
    tripo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tripo_multiview.py")
    subprocess.run([sys.executable, tripo,
                    "--front", paths["front"], "--left", paths["left"],
                    "--back", paths["back"], "--right", paths["right"],
                    "--out", os.path.join(out, "character.glb")], check=True)


def main():
    ap = argparse.ArgumentParser(description="One picture or description -> Percfect 3D-ready shots")
    ap.add_argument("source", help="an image file, or a description in quotes")
    ap.add_argument("--out", default="percfect_out", help="output folder")
    ap.add_argument("--tripo", action="store_true", help="send the four shots to Tripo for a GLB")
    ap.add_argument("--spin", action="store_true", help=argparse.SUPPRESS)  # always included now
    args = ap.parse_args()

    headers = {"Authorization": f"Bearer {api_key()}"}
    print("1/3  Sending to Percfect...")
    job_id = start(args.source, headers)
    print("2/3  Building your character...")
    data = wait(job_id, headers)
    print("3/3  Downloading...")
    paths = download_all(data, args.out)
    if args.tripo:
        to_tripo(paths, args.out)


if __name__ == "__main__":
    main()
