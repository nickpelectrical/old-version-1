#!/usr/bin/env python3
"""Ship 3D PRIVATE law: login/admin gates, gitignore GLBs, law doc, logbook.

Run on GitHub Actions (shell broken on agent). Idempotent.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GITIGNORE = """\
.env
data/
ADMIN_QUEUE/
__pycache__/
*.pyc
*.pyo
venv/
.venv/
*.egg-info/
dist/
.DS_Store
.agents/
skills-lock.json
kodi_addon/

# Agent secrets — never commit
HANDOFFS/keys.txt
keys.txt

# 3D PRIVATE (Nick law: anything 3D is private — not a public dump)
# Bodies / stages stay local or on private storage; code may still reference paths.
assets_3d/
static/user_glb_characters/
static/motion-lab/*.glb
prototypes/*.glb
**/*.glb
!static/motion-lab/.gitkeep
"""

LAW_DOC = """\
# 3D = PRIVATE (Nick law — locked 2026-07-19)

**Anything 3D is private.** Not a public showcase dump.  
GitHub: **private repo** is OK; **public** is not.

## Product surfaces

| Surface | Access |
|---------|--------|
| `/studios/3d/rivals` | Admin only |
| `/studios/3d/field` · `/crew` | Admin only |
| `/studios/3d/colosseum` | Admin only |
| `/3d` generate / stage | Login for gen/upload; treat as private product |
| Library **3D** tab · upload GLB | Logged-in user only |
| `assets_3d/` · `*.glb` masters | Local / private storage — **gitignored** |

## Git

- Repo: `github.com/nickpelectrical/percfectstudios` → must stay **private**
- Ignore: `assets_3d/`, `static/user_glb_characters/`, `*.glb` (see `.gitignore`)
- Keys never committed (`HANDOFFS/keys.txt`, `.env`)

## Agents

Do not open 3D prototypes in public marketing, public nav, or public GitHub samples without Nick’s explicit OK.
"""

LOG_ENTRY = """\
## 2026-07-19 · Voltage · 3D PRIVATE law locked

- Nick: **anything 3D is private** (GitHub private OK; not public dump).
- `.gitignore`: `assets_3d/`, `*.glb`, `static/user_glb_characters/`, motion-lab glbs.
- `/studios/3d/field` + `/crew` → **admin-only** (was open).
- `/3d` · `/studios/3d` → **login_required**.
- Doc: `HANDOFFS/3D_PRIVATE.md`.
- Rivals / Colosseum already admin. Deploy when Nick says.

"""

INSPECT_GLB = r'''#!/usr/bin/env python3
"""Inspect GLB files for meshes, skins/rig, bones, animations, materials.

Usage:
  python3 scripts/inspect_glb_rig.py path/to/file.glb
  python3 scripts/inspect_glb_rig.py --all   # scan common Percfect roots
  python3 scripts/inspect_glb_rig.py --json  # machine-readable
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_ROOTS = [
    ROOT / "assets_3d",
    ROOT / "static" / "motion-lab",
    ROOT / "static" / "user_glb_characters",
    ROOT / "prototypes",
]


def _read_glb_json(path: Path) -> Dict[str, Any]:
    data = path.read_bytes()
    if len(data) < 12:
        raise ValueError("file too small")
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:  # glTF
        raise ValueError(f"not a GLB (magic={magic:#x})")
    # chunk 0 should be JSON
    off = 12
    chunk_len, chunk_type = struct.unpack_from("<II", data, off)
    off += 8
    if chunk_type != 0x4E4F534A:  # JSON
        raise ValueError(f"first chunk not JSON (type={chunk_type:#x})")
    raw = data[off : off + chunk_len]
    # strip padding nulls
    raw = raw.rstrip(b"\x00")
    return json.loads(raw.decode("utf-8"))


def inspect_glb(path: Path) -> Dict[str, Any]:
    st = path.stat()
    out: Dict[str, Any] = {
        "path": str(path),
        "name": path.name,
        "size_mb": round(st.st_size / (1024 * 1024), 3),
        "size_bytes": st.st_size,
        "ok": False,
        "error": None,
    }
    try:
        g = _read_glb_json(path)
    except Exception as e:
        out["error"] = str(e)
        return out

    out["ok"] = True
    asset = g.get("asset") or {}
    out["generator"] = asset.get("generator")
    out["gltf_version"] = asset.get("version")

    nodes = g.get("nodes") or []
    meshes = g.get("meshes") or []
    skins = g.get("skins") or []
    anims = g.get("animations") or []
    mats = g.get("materials") or []
    accessors = g.get("accessors") or []
    scenes = g.get("scenes") or []

    out["node_count"] = len(nodes)
    out["mesh_count"] = len(meshes)
    out["skin_count"] = len(skins)
    out["animation_count"] = len(anims)
    out["material_count"] = len(mats)
    out["scene_count"] = len(scenes)

    joint_names: List[str] = []
    for skin in skins:
        joints = skin.get("joints") or []
        for ji in joints:
            if 0 <= ji < len(nodes):
                n = nodes[ji].get("name") or f"node_{ji}"
                joint_names.append(n)
    seen = set()
    bones_unique = []
    for n in joint_names:
        if n not in seen:
            seen.add(n)
            bones_unique.append(n)
    out["bone_count"] = len(bones_unique)
    out["bones"] = bones_unique[:80]
    out["bones_truncated"] = len(bones_unique) > 80

    mesh_info = []
    for i, m in enumerate(meshes):
        name = m.get("name") or f"mesh_{i}"
        prims = m.get("primitives") or []
        has_joints = False
        has_weights = False
        attrs = []
        for p in prims:
            a = p.get("attributes") or {}
            attrs.extend(a.keys())
            if "JOINTS_0" in a:
                has_joints = True
            if "WEIGHTS_0" in a:
                has_weights = True
        mesh_info.append(
            {
                "name": name,
                "primitives": len(prims),
                "skinned": has_joints and has_weights,
                "attrs": sorted(set(attrs)),
            }
        )
    out["meshes"] = mesh_info
    out["any_skinned_mesh"] = any(m["skinned"] for m in mesh_info)

    anim_info = []
    for i, a in enumerate(anims):
        name = a.get("name") or f"anim_{i}"
        channels = a.get("channels") or []
        samplers = a.get("samplers") or []
        targets = []
        for ch in channels:
            t = ch.get("target") or {}
            node_i = t.get("node")
            path = t.get("path")
            node_name = None
            if node_i is not None and 0 <= node_i < len(nodes):
                node_name = nodes[node_i].get("name") or f"node_{node_i}"
            targets.append({"node": node_name, "path": path})
        duration = None
        for s in samplers:
            inp = s.get("input")
            if inp is not None and 0 <= inp < len(accessors):
                acc = accessors[inp]
                mx = acc.get("max")
                if mx and isinstance(mx, list) and mx:
                    try:
                        d = float(mx[0])
                        duration = d if duration is None else max(duration, d)
                    except (TypeError, ValueError):
                        pass
        anim_info.append(
            {
                "name": name,
                "channels": len(channels),
                "samplers": len(samplers),
                "duration_sec": round(duration, 3) if duration is not None else None,
                "target_paths": sorted({t["path"] for t in targets if t.get("path")}),
            }
        )
    out["animations"] = anim_info
    out["animation_names"] = [a["name"] for a in anim_info]

    mat_names = []
    has_emissive = False
    has_normal = False
    has_metallic = False
    for i, m in enumerate(mats):
        mat_names.append(m.get("name") or f"mat_{i}")
        pbr = m.get("pbrMetallicRoughness") or {}
        if pbr.get("metallicRoughnessTexture") or pbr.get("baseColorTexture"):
            has_metallic = True
        if m.get("normalTexture"):
            has_normal = True
        if m.get("emissiveTexture") or m.get("emissiveFactor"):
            has_emissive = True
    out["materials"] = mat_names[:40]
    out["features"] = {
        "rigged": out["skin_count"] > 0 and out["any_skinned_mesh"],
        "has_skins": out["skin_count"] > 0,
        "has_animations": out["animation_count"] > 0,
        "has_textures_pbr": has_metallic,
        "has_normal_maps": has_normal,
        "has_emissive": has_emissive,
        "walk_clip_likely": any(
            any(k in (n or "").lower() for k in ("walk", "run", "jog", "locomotion", "cycle"))
            for n in out["animation_names"]
        ),
        "idle_clip_likely": any(
            any(k in (n or "").lower() for k in ("idle", "stand", "tpose", "t-pose", "rest"))
            for n in out["animation_names"]
        ),
    }

    f = out["features"]
    if f["rigged"] and f["has_animations"]:
        out["summary"] = "RIGGED + ANIMATED"
    elif f["rigged"]:
        out["summary"] = "RIGGED (no baked clips — procedural walk on stage)"
    elif f["has_animations"]:
        out["summary"] = "ANIMATED mesh (check if skinned)"
    else:
        out["summary"] = "STATIC mesh (no skin / no anims)"

    return out


def find_glbs(roots: List[Path]) -> List[Path]:
    found = []
    for r in roots:
        if not r.exists():
            continue
        for p in r.rglob("*.glb"):
            if "node_modules" in p.parts:
                continue
            found.append(p)
    uniq = {}
    for p in found:
        try:
            uniq[p.resolve()] = p
        except Exception:
            uniq[p] = p
    return sorted(uniq.values(), key=lambda x: str(x).lower())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*", help="GLB files or dirs")
    ap.add_argument("--all", action="store_true", help="Scan default Percfect roots")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    files: List[Path] = []
    if args.all or not args.paths:
        files = find_glbs(DEFAULT_ROOTS)
    for p in args.paths:
        path = Path(p)
        if path.is_dir():
            files.extend(find_glbs([path]))
        elif path.is_file():
            files.append(path)

    seen = set()
    ordered = []
    for f in files:
        k = str(f.resolve()) if f.exists() else str(f)
        if k not in seen:
            seen.add(k)
            ordered.append(f)

    results = [inspect_glb(f) for f in ordered]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    print(f"Found {len(results)} GLB(s)\n")
    print(f"{'NAME':<42} {'MB':>7} {'SKIN':>5} {'BONES':>6} {'ANIMS':>6}  SUMMARY")
    print("-" * 100)
    for r in results:
        if not r.get("ok"):
            print(f"{r['name']:<42} {r.get('size_mb',0):>7}  ERR: {r.get('error')}")
            continue
        print(
            f"{r['name']:<42} {r['size_mb']:>7.2f} {r['skin_count']:>5} {r['bone_count']:>6} "
            f"{r['animation_count']:>6}  {r['summary']}"
        )

    print("\n=== DETAIL ===\n")
    for r in results:
        print(f"## {r['name']}")
        print(f"  path: {r['path']}")
        print(f"  size: {r.get('size_mb')} MB")
        if not r.get("ok"):
            print(f"  ERROR: {r.get('error')}\n")
            continue
        print(f"  generator: {r.get('generator')}  glTF: {r.get('gltf_version')}")
        print(f"  meshes: {r['mesh_count']}  skins: {r['skin_count']}  bones: {r['bone_count']}  anims: {r['animation_count']}  mats: {r['material_count']}")
        print(f"  features: {r['features']}")
        if r.get("animation_names"):
            print(f"  animation names: {r['animation_names']}")
            for a in r.get("animations") or []:
                print(
                    f"    - {a['name']}: {a['channels']} ch, duration={a['duration_sec']}s, paths={a['target_paths']}"
                )
        if r.get("bones"):
            preview = ", ".join(r["bones"][:20])
            more = f" … (+{r['bone_count']-20})" if r["bone_count"] > 20 else ""
            print(f"  bones (sample): {preview}{more}")
        if r.get("meshes"):
            for m in r["meshes"][:8]:
                print(f"  mesh: {m['name']} skinned={m['skinned']} prims={m['primitives']} attrs={m['attrs'][:12]}")
        print(f"  → {r['summary']}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def patch_app_py(path: Path) -> bool:
    """Add login_required on /3d and admin gate on field/crew. Returns True if changed."""
    text = path.read_text(encoding="utf-8")
    orig = text

    # --- /3d login_required ---
    if "Login required (Nick: 3D private)" not in text:
        pat = re.compile(
            r'(@app\.route\("/3d"\)\s*\n'
            r'@app\.route\("/studios/3d"\)\s*\n'
            r'@app\.route\("/studios/3d-games"\)\s*\n)'
            r'(?!@login_required\n)'
            r'(def percfect_3d_page\(\):)',
            re.M,
        )
        text2, n = pat.subn(r"\1@login_required\n\2", text, count=1)
        if n:
            text = text2
            print("app.py: added @login_required on /3d")
        elif "@login_required\ndef percfect_3d_page" not in text and "def percfect_3d_page" in text:
            text = text.replace(
                "def percfect_3d_page():",
                "@login_required\ndef percfect_3d_page():",
                1,
            )
            print("app.py: added @login_required (looser) on percfect_3d_page")

        text = text.replace(
            'def percfect_3d_page():\n    """Dedicated 3D stage page — heavy Three.js / GLB.',
            'def percfect_3d_page():\n    """Dedicated 3D stage page — heavy Three.js / GLB. Login required (Nick: 3D private).',
            1,
        )
        if "Login required (Nick: 3D private)" not in text:
            text = text.replace(
                "def percfect_3d_page():\n",
                'def percfect_3d_page():\n    """Dedicated 3D stage page — heavy Three.js / GLB. Login required (Nick: 3D private)."""\n',
                1,
            )
            text = re.sub(
                r'def percfect_3d_page\(\):\n    """Dedicated 3D stage page — heavy Three\.js / GLB\. Login required \(Nick: 3D private\)\."""\n    """',
                'def percfect_3d_page():\n    """Dedicated 3D stage page — heavy Three.js / GLB. Login required (Nick: 3D private).',
                text,
                count=1,
            )
    else:
        print("app.py: /3d already login gated")

    # --- field/crew admin ---
    if "Nick: anything 3D is private" not in text:
        if "def agent_field_page" in text:
            field_idx = text.find('def agent_field_page')
            snippet = text[field_idx : field_idx + 600]
            if "_rivals_require_admin" not in snippet:
                text = text.replace(
                    "def agent_field_page():\n",
                    "def agent_field_page():\n"
                    '    """AGENT FIELD — full crew on grass. ADMIN ONLY (Nick: anything 3D is private)."""\n'
                    "    gate = _rivals_require_admin()\n"
                    "    if gate is None:\n"
                    '        return redirect(url_for("login", next=request.path))\n'
                    "    if gate is False:\n"
                    '        return jsonify({"error": "Not found."}), 404\n',
                    1,
                )
                text = re.sub(
                    r'def agent_field_page\(\):\n'
                    r'    """AGENT FIELD — full crew on grass\. ADMIN ONLY \(Nick: anything 3D is private\)\."""\n'
                    r'    gate = _rivals_require_admin\(\)\n'
                    r'    if gate is None:\n'
                    r'        return redirect\(url_for\("login", next=request\.path\)\)\n'
                    r'    if gate is False:\n'
                    r'        return jsonify\(\{"error": "Not found\."\}\), 404\n'
                    r'    """[^"]*"""\n',
                    'def agent_field_page():\n'
                    '    """AGENT FIELD — full crew on grass. ADMIN ONLY (Nick: anything 3D is private)."""\n'
                    "    gate = _rivals_require_admin()\n"
                    "    if gate is None:\n"
                    '        return redirect(url_for("login", next=request.path))\n'
                    "    if gate is False:\n"
                    '        return jsonify({"error": "Not found."}), 404\n',
                    text,
                    count=1,
                )
                print("app.py: admin gate on field/crew")
            else:
                text = text.replace(
                    "def agent_field_page():\n",
                    "def agent_field_page():\n"
                    '    """AGENT FIELD — full crew on grass. ADMIN ONLY (Nick: anything 3D is private)."""\n',
                    1,
                )
                text = re.sub(
                    r'def agent_field_page\(\):\n'
                    r'    """AGENT FIELD — full crew on grass\. ADMIN ONLY \(Nick: anything 3D is private\)\."""\n'
                    r'    """[^"]*"""\n',
                    'def agent_field_page():\n'
                    '    """AGENT FIELD — full crew on grass. ADMIN ONLY (Nick: anything 3D is private)."""\n',
                    text,
                    count=1,
                )
                print("app.py: field already admin; tagged docstring")
    else:
        print("app.py: field already 3D private tagged")

    if text != orig:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def main() -> None:
    # .gitignore
    gi = ROOT / ".gitignore"
    gi.write_text(GITIGNORE, encoding="utf-8")
    print(".gitignore written")

    # law doc
    law = ROOT / "HANDOFFS" / "3D_PRIVATE.md"
    law.parent.mkdir(parents=True, exist_ok=True)
    law.write_text(LAW_DOC, encoding="utf-8")
    print("HANDOFFS/3D_PRIVATE.md written")

    # inspect script
    insp = ROOT / "scripts" / "inspect_glb_rig.py"
    insp.write_text(INSPECT_GLB, encoding="utf-8")
    print("scripts/inspect_glb_rig.py written")

    # logbook prepend
    log = ROOT / "AI_LOGBOOK.md"
    if log.is_file():
        cur = log.read_text(encoding="utf-8")
        if "3D PRIVATE law locked" not in cur:
            if cur.startswith("# AI LOGBOOK"):
                lines = cur.splitlines(keepends=True)
                if lines:
                    rest = "".join(lines[1:]).lstrip("\n")
                    new = lines[0]
                    if not new.endswith("\n"):
                        new += "\n"
                    new += "\n" + LOG_ENTRY + "\n" + rest
                    log.write_text(new, encoding="utf-8")
                else:
                    log.write_text("# AI LOGBOOK — every AI logs every change here (newest at top)\n\n" + LOG_ENTRY, encoding="utf-8")
            else:
                log.write_text(LOG_ENTRY + "\n" + cur, encoding="utf-8")
            print("AI_LOGBOOK privacy entry prepended")
        else:
            print("AI_LOGBOOK already has privacy entry")
    else:
        log.write_text("# AI LOGBOOK — every AI logs every change here (newest at top)\n\n" + LOG_ENTRY, encoding="utf-8")
        print("AI_LOGBOOK created")

    # app.py gates
    app = ROOT / "app.py"
    if app.is_file():
        changed = patch_app_py(app)
        print("app.py changed" if changed else "app.py unchanged")
    else:
        raise SystemExit("app.py missing")

    print("DONE")


if __name__ == "__main__":
    main()
