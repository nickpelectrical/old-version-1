#!/usr/bin/env python3
"""
Percfect -> Tripo: four reference PNGs in, one GLB out.

Usage:
    pip install requests
    python tripo_multiview.py --front front.png --left left.png --back back.png --right right.png
    (optional) --out my_character.glb  --model v3.1-20260211

API key: reads TRIPO_API_KEY from your environment; if it's not set, it asks you to paste it.
"""
import argparse
import getpass
import os
import sys
import time

import requests

BASE_URL = "https://openapi.tripo3d.ai/v3"
DEFAULT_MODEL = "v3.1-20260211"   # Tripo H3.1
POLL_SECONDS = 3
TIMEOUT_SECONDS = 600


def fail(msg, resp=None):
    print(f"\n[ERROR] {msg}")
    if resp is not None:
        print(f"  HTTP {resp.status_code}: {resp.text[:800]}")
    sys.exit(1)


def upload_png(path, headers):
    """Upload one PNG to Tripo, return its file_token."""
    if not os.path.isfile(path):
        fail(f"File not found: {path}")
    with open(path, "rb") as f:
        resp = requests.post(
            f"{BASE_URL}/files",
            headers={"Authorization": headers["Authorization"]},
            files={"file": (os.path.basename(path), f, "image/png")},
            timeout=120,
        )
    if not resp.ok:
        fail(f"Upload failed for {path}", resp)
    data = resp.json().get("data", {})
    token = data.get("file_token") or data.get("image_token")
    if not token:
        fail(f"No file_token returned for {path}", resp)
    print(f"  uploaded {os.path.basename(path)} -> {token}")
    return token


def create_task(tokens, model, headers):
    """Start the multiview-to-model task. Tripo wants exactly 4 views in order: front, left, back, right."""
    payload = {
        "model": model,
        "files": [{"type": "png", "file_token": t} for t in tokens],
        "texture": True,
        "pbr": True,
    }
    resp = requests.post(f"{BASE_URL}/generation/multiview-to-model",
                         headers=headers, json=payload, timeout=60)
    if not resp.ok or resp.json().get("code") != 0:
        fail("Could not create the multiview task", resp)
    return resp.json()["data"]["task_id"]


def wait_for_task(task_id, headers):
    start = time.time()
    while True:
        resp = requests.get(f"{BASE_URL}/tasks/{task_id}", headers=headers, timeout=30)
        if not resp.ok:
            fail("Task status check failed", resp)
        data = resp.json()["data"]
        status = data.get("status")
        print(f"  status: {status}  progress: {data.get('progress', 0)}%", end="\r")
        if status == "success":
            print()
            return data
        if status in ("failed", "cancelled", "banned", "expired"):
            print()
            fail(f"Task ended with status '{status}': {data}")
        if time.time() - start > TIMEOUT_SECONDS:
            fail("Timed out waiting for Tripo")
        time.sleep(POLL_SECONDS)


def download(url, out_path):
    resp = requests.get(url, timeout=300)
    if not resp.ok:
        fail("GLB download failed", resp)
    with open(out_path, "wb") as f:
        f.write(resp.content)


def main():
    ap = argparse.ArgumentParser(description="Four reference PNGs -> Tripo -> GLB")
    ap.add_argument("--front", required=True)
    ap.add_argument("--left", required=True)
    ap.add_argument("--back", required=True)
    ap.add_argument("--right", required=True)
    ap.add_argument("--out", default="character.glb")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args()

    api_key = os.environ.get("TRIPO_API_KEY") or getpass.getpass("Paste your Tripo API key: ").strip()
    if not api_key:
        fail("No API key provided")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    print("1/4  Uploading reference shots...")
    tokens = [upload_png(p, headers) for p in (args.front, args.left, args.back, args.right)]

    print("2/4  Sending to Tripo multiview-to-model...")
    task_id = create_task(tokens, args.model, headers)
    print(f"  task_id: {task_id}")

    print("3/4  Waiting for Tripo to build the model...")
    result = wait_for_task(task_id, headers)

    # Model URLs expire after ~5 minutes, so download right away.
    print("4/4  Downloading GLB...")
    model_url = result.get("output", {}).get("model_url")
    if not model_url:
        fail(f"No model_url in task output: {result.get('output')}")
    download(model_url, args.out)
    print(f"\nDone -> {os.path.abspath(args.out)}")

    preview = result.get("output", {}).get("rendered_image_url")
    if preview:
        print(f"Preview render (expires soon): {preview}")


if __name__ == "__main__":
    main()
