#!/usr/bin/env python3
"""One-shot Meshy-6 multi-image create+poll diagnostic. Never prints full API key."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Load .env POYO_API_KEY without printing
env_path = ROOT / ".env"
if env_path.is_file():
    for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip().startswith("POYO_API_KEY=") and not os.environ.get("POYO_API_KEY"):
            os.environ["POYO_API_KEY"] = line.split("=", 1)[1].strip().strip('"').strip("'")
        if line.strip().startswith("POYO_API_BASE=") and not os.environ.get("POYO_API_BASE"):
            os.environ["POYO_API_BASE"] = line.split("=", 1)[1].strip().strip('"').strip("'")

import poyo_client  # noqa: E402

key = (os.environ.get("POYO_API_KEY") or "").strip()
print(f"key_present={bool(key)} key_len={len(key)} prefix={key[:6]+'...' if len(key)>=6 else '?'}")
print(f"configured={poyo_client.is_configured()} base={poyo_client._poyo_api_base()}")
print(f"model={poyo_client.POYO_MODEL_MESHY_6}")

# 4 public sample images (same object-ish stock photos; multi-image accepts any 1-4)
images = [
    "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=512&h=512&fit=crop",
    "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=512&h=512&fit=crop",
    "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=512&h=512&fit=crop",
    "https://images.unsplash.com/photo-1529626455594-4ff0802cfb7e?w=512&h=512&fit=crop",
]

print("CREATE submit…")
t0 = time.time()
try:
    created = poyo_client.create_meshy_task(
        image_urls=images,
        options={
            "enable_rigging": True,
            "enable_animation": True,
            "enable_texture": True,
            "enable_pbr": True,
            "enable_safety_checker": False,
        },
    )
    print(f"create_ok keys={list(created.keys())[:12]}")
    print(f"create_body={json.dumps(created)[:800]}")
    task_id = poyo_client._task_id_from_create(created)
    print(f"task_id={task_id}")
except Exception as e:
    print(f"CREATE_FAILED type={type(e).__name__} err={e}")
    sys.exit(2)

print("POLL until finished/failed or 180s…")
deadline = time.time() + 180
last_st = ""
final = None
while time.time() < deadline:
    try:
        data = poyo_client.get_task(task_id)
        st = poyo_client._status_of(data)
        if st != last_st:
            print(f"status={st} elapsed={time.time()-t0:.1f}s")
            last_st = st
        if st in {"succeeded", "success", "completed", "complete", "done", "finished"}:
            final = data
            break
        if st in {"failed", "error", "canceled", "cancelled", "rejected"}:
            print(f"TASK_FAILED body={json.dumps(data)[:1200]}")
            sys.exit(3)
    except Exception as e:
        print(f"poll_err={e}")
    time.sleep(5)

if not final:
    print(f"TIMEOUT last_status={last_st} elapsed={time.time()-t0:.1f}s")
    # one more fetch for partial
    try:
        print(json.dumps(poyo_client.get_task(task_id))[:1200])
    except Exception as e:
        print(f"final_fetch_err={e}")
    sys.exit(4)

glb = poyo_client._output_glb_url(final)
print(f"finished glb_url={glb}")
print(f"final_keys={list(final.keys())}")
inner = final.get("data") if isinstance(final.get("data"), dict) else {}
if isinstance(inner, dict):
    files = inner.get("files") or []
    print(f"files_count={len(files) if isinstance(files, list) else 'n/a'}")
    if isinstance(files, list):
        for f in files[:8]:
            if isinstance(f, dict):
                print(
                    f"  file label={f.get('label')!r} type={f.get('file_type')!r} "
                    f"fmt={f.get('format')!r} url={(f.get('file_url') or '')[:100]}"
                )
print("OK" if glb else "NO_GLB")
sys.exit(0 if glb else 5)
