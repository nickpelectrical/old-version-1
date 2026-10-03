#!/usr/bin/env python3
"""
Percfect character, PREVIEW: see the front image first, change it as many
times as you like ("put her in a red shirt"), then make the 4 shots + 360.

Setup (once):
    pip install requests pillow
    Paste your API key below (Percfect → Re-Up → API Keys).
    Keep percfect_character.py in the same folder (this script uses it).

Usage:
    python percfect_character_preview.py me.jpg
    python percfect_character_preview.py "a pirate princess in a red coat"
    python percfect_character_preview.py me.jpg --3d      # then make a 3D model (.glb) with Percfect

Changes describe looks only: clothing, hair, colors, extras. Not names.
"""

# ▼▼▼ PASTE YOUR PERCFECT API KEY HERE ▼▼▼
API_KEY = ""
# ▲▲▲ (or set the PERCFECT_API_KEY environment variable) ▲▲▲

import argparse
import os
import subprocess
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import percfect_character as pc  # noqa: E402


def show(path):
    """Open the image in the computer's normal viewer."""
    try:
        if sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        elif os.name == "nt":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            subprocess.run(["xdg-open", path], check=False)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(description="Preview the front, edit it, then make the 4 shots")
    ap.add_argument("source", help="an image file, or a description in quotes")
    ap.add_argument("--out", default="percfect_out", help="output folder")
    ap.add_argument("--no-3d", dest="make_3d", action="store_false",
                    help="stop after the 4 shots + 360 (skip the 3D model)")
    ap.add_argument("--3d", dest="make_3d", action="store_true", help=argparse.SUPPRESS)
    ap.set_defaults(make_3d=True)
    args = ap.parse_args()

    if API_KEY:
        pc.API_KEY = API_KEY
    headers = {"Authorization": f"Bearer {pc.api_key()}"}
    base = pc.BASE_URL

    answer = input("Want to preview your front image first before rendering your 4 shots? (y/n): ")
    if not answer.strip().lower().startswith("y"):
        print("1/3  Sending to Percfect...")
        job_id = pc.start(args.source, headers)
        data = pc.wait(job_id, headers)
        print("3/3  Downloading...")
        pc.download_all(data, args.out)
        if args.make_3d:
            pc.to_percfect_3d(headers, job_id, args.out)
        return

    os.makedirs(args.out, exist_ok=True)
    front = os.path.join(args.out, "front.png")
    print("Making your front image...")
    job_id = pc.start(args.source, headers, preview=True)
    data = pc.wait(job_id, headers, until=("preview",))

    while True:
        pc.save(data["outputs"]["front"], front)
        show(front)
        if data.get("edit_error"):
            print(f"  ({data['edit_error']})")
        change = input("Happy with it? Press Enter to make the 4 shots, type a change, or q to quit: ").strip()
        if change.lower() in ("q", "quit", "exit"):
            print(f"Stopped. Your front image is in {os.path.abspath(front)}")
            return
        if not change:
            break
        r = requests.post(f"{base}/api/v1/characters/{job_id}/edit", headers=headers,
                          json={"change": change}, timeout=60)
        if r.status_code != 202:
            pc.fail("could not make that change", r)
        print(f"  changing it ({r.json()['credits_charged']} credits)...")
        data = pc.wait(job_id, headers, until=("preview",))

    r = requests.post(f"{base}/api/v1/characters/{job_id}/approve", headers=headers, timeout=60)
    if r.status_code != 202:
        pc.fail("could not start the 4 shots", r)
    print(f"Making the 360 and your 4 shots ({r.json()['credits_charged']} credits)...")
    data = pc.wait(job_id, headers)
    print("Downloading...")
    pc.download_all(data, args.out)
    if args.make_3d:
        pc.to_percfect_3d(headers, job_id, args.out)


if __name__ == "__main__":
    main()
