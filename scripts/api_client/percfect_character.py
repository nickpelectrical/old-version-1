#!/usr/bin/env python3
"""
Percfect character: send ONE picture, get back four reference shots
(front, left, back, right on white) and optionally a 360 spin.

Usage:
    pip install requests pillow
    export PERCFECT_API_KEY="pk_live_..."
    python percfect_character.py me.jpg
    python percfect_character.py me.jpg --spin           # also get the 360 video
    python percfect_character.py me.jpg --tripo          # then send the 4 shots to Tripo -> GLB
"""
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


def main():
    ap = argparse.ArgumentParser(description="One picture -> Percfect four-shot character")
    ap.add_argument("image")
    ap.add_argument("--spin", action="store_true", help="also return the 360 video")
    ap.add_argument("--out", default="percfect_out", help="output folder")
    ap.add_argument("--tripo", action="store_true", help="send the four shots to Tripo for a GLB")
    args = ap.parse_args()

    if not os.path.isfile(args.image):
        fail(f"file not found: {args.image}")
    mime = mimetypes.guess_type(args.image)[0] or ""
    if mime not in ("image/png", "image/jpeg", "image/webp"):
        fail("image must be PNG, JPEG, or WEBP")

    key = os.environ.get("PERCFECT_API_KEY") or getpass.getpass("Paste your Percfect API key: ").strip()
    headers = {"Authorization": f"Bearer {key}"}

    print("1/3  Sending your picture to Percfect...")
    with open(args.image, "rb") as f:
        r = requests.post(f"{BASE_URL}/api/v1/characters", headers=headers,
                          files={"image": (os.path.basename(args.image), f, mime)},
                          data={"include_360": str(args.spin).lower()}, timeout=120)
    if r.status_code != 202:
        fail("could not start the character", r)
    job = r.json()
    print(f"  job {job['job_id']} started ({job['credits_charged']} credits)")

    print("2/3  Building your character...")
    start = time.time()
    while True:
        if time.time() - start > TIMEOUT_SECONDS:
            fail("timed out")
        try:
            r = requests.get(f"{BASE_URL}/api/v1/characters/{job['job_id']}",
                             headers=headers, timeout=60)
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
            break
        if data["status"] == "failed":
            print()
            fail(f"generation failed (credits refunded): {data.get('error')}")
        time.sleep(POLL_SECONDS)

    print("3/3  Downloading...")
    os.makedirs(args.out, exist_ok=True)
    outs = data["outputs"]
    paths = {}
    for v in VIEWS:
        paths[v] = os.path.join(args.out, f"{v}.png")
        save(outs[v], paths[v])
    if args.spin and outs.get("spin_360"):
        save(outs["spin_360"], os.path.join(args.out, "spin_360.mp4"))

    print(f"\nDone -> {os.path.abspath(args.out)}")

    if args.tripo:
        print("\nHanding the four shots to Tripo...")
        tripo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tripo_multiview.py")
        subprocess.run([sys.executable, tripo,
                        "--front", paths["front"], "--left", paths["left"],
                        "--back", paths["back"], "--right", paths["right"],
                        "--out", os.path.join(args.out, "character.glb")], check=True)


if __name__ == "__main__":
    main()
