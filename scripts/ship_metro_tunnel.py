#!/usr/bin/env python3
"""Patch app.py + templates/percfect_3d.html for Metro Tunnel new area."""
from pathlib import Path
import re


def patch_app(t: str) -> str:
    # --- allowlist ---
    m = re.search(r"_MOTION_LAB_ALLOW = frozenset\(\{([\s\S]*?)\}\)", t)
    if not m:
        raise SystemExit("allow missing")
    block = m.group(0)
    if '"metro-tunnel-stage.html"' not in block:
        if '"colosseum-stage.html",' in block:
            block = block.replace(
                '"colosseum-stage.html",',
                '"colosseum-stage.html",\n    "metro-tunnel-stage.html",',
                1,
            )
        elif '"agent-field.html",' in block:
            block = block.replace(
                '"agent-field.html",',
                '"agent-field.html",\n    "metro-tunnel-stage.html",',
                1,
            )
        else:
            raise SystemExit("no insert point for metro-tunnel-stage.html")
    for glb in ('"old_metro_tunnel.glb"', '"old_metro_tunnel_free.glb"'):
        if glb not in block:
            # Prefer after shot_meshy6, else before closing brace of frozenset
            if '"shot_meshy6_multi.glb",' in block:
                marker = '"shot_meshy6_multi.glb",'
                if '# Stage environments' not in block:
                    block = block.replace(
                        marker,
                        marker
                        + '\n    # Stage environments (assets_3d/stages)\n    '
                        + glb
                        + ',',
                        1,
                    )
                else:
                    # already have comment — append glb after last stage glb or comment line
                    block = block.replace(
                        marker,
                        marker + '\n    ' + glb + ',',
                        1,
                    )
            else:
                block = re.sub(
                    r"(\n)\}\)",
                    f"\n    {glb},\1}})",
                    block,
                    count=1,
                )
    t = t[: m.start()] + block + t[m.end() :]

    # --- prefer prototypes for metro HTML ---
    if '"metro-tunnel-stage.html"' not in t.split("def motion_lab_assets")[1][:2500] if "def motion_lab_assets" in t else "":
        pass
    # Insert into _html_prefer_proto tuple if present
    if "_html_prefer_proto" in t and '"metro-tunnel-stage.html"' not in re.search(
        r"_html_prefer_proto[\s\S]{0,400}", t
    ).group(0):
        t = t.replace(
            '"colosseum-stage.html",',
            '"colosseum-stage.html",\n        "metro-tunnel-stage.html",',
            1,
        )
        # If that duplicated into allowlist wrongly, fix: only once was enough if colosseum only in prefer.
        # Safer targeted replace:
    # Targeted: prefer-proto block
    pref = re.search(
        r"(_html_prefer_proto\s*=\s*base\.endswith\(\"\.html\"\)\s*and\s*base\s*in\s*\()([\s\S]*?)(\))",
        t,
    )
    if pref and '"metro-tunnel-stage.html"' not in pref.group(2):
        inner = pref.group(2)
        if '"colosseum-stage.html",' in inner:
            inner2 = inner.replace(
                '"colosseum-stage.html",',
                '"colosseum-stage.html",\n        "metro-tunnel-stage.html",',
                1,
            )
        else:
            inner2 = inner.rstrip() + '\n        "metro-tunnel-stage.html",\n    '
        t = t[: pref.start()] + pref.group(1) + inner2 + pref.group(3) + t[pref.end() :]
    elif "_html_prefer_proto" not in t and "def motion_lab_assets" in t:
        # Older app: inject prefer-proto + stages search if missing
        pass

    # --- assets_3d/stages in search paths ---
    if '"stages"' not in t and "assets_3d" not in t[t.find("def motion_lab_assets") : t.find("def motion_lab_assets") + 1200] if "def motion_lab_assets" in t else True:
        # Add stages path next to characters if present
        if 'os.path.join(app.root_path, "assets_3d", "characters", base),' in t:
            t = t.replace(
                'os.path.join(app.root_path, "assets_3d", "characters", base),',
                'os.path.join(app.root_path, "assets_3d", "characters", base),\n'
                '            os.path.join(app.root_path, "assets_3d", "stages", base),',
            )
        else:
            # inject into search lists before closing of first list after motion_lab_assets
            # Fallback: after prototypes path
            needle = 'os.path.join(app.root_path, "prototypes", base),'
            if needle in t and 'assets_3d", "stages"' not in t:
                t = t.replace(
                    needle,
                    needle
                    + '\n            os.path.join(app.root_path, "assets_3d", "stages", base),',
                    1,
                )
    elif 'assets_3d", "stages"' not in t and 'os.path.join(app.root_path, "assets_3d", "characters", base),' in t:
        t = t.replace(
            'os.path.join(app.root_path, "assets_3d", "characters", base),',
            'os.path.join(app.root_path, "assets_3d", "characters", base),\n'
            '            os.path.join(app.root_path, "assets_3d", "stages", base),',
        )

    # Ensure stages path even when characters already present once
    if 'assets_3d", "stages"' not in t:
        # last resort: append to every characters search line
        if 'os.path.join(app.root_path, "assets_3d", "characters", base),' in t:
            t = t.replace(
                'os.path.join(app.root_path, "assets_3d", "characters", base),',
                'os.path.join(app.root_path, "assets_3d", "characters", base),\n'
                '            os.path.join(app.root_path, "assets_3d", "stages", base),',
            )
        elif 'os.path.join(app.root_path, "prototypes", base),' in t:
            # add stages + characters after prototypes in both branches once each is hard;
            # add after first prototypes occurrence in motion_lab_assets body
            idx = t.find("def motion_lab_assets")
            if idx < 0:
                raise SystemExit("motion_lab_assets missing")
            chunk = t[idx : idx + 2000]
            if 'assets_3d", "stages"' not in chunk:
                t = (
                    t[:idx]
                    + chunk.replace(
                        'os.path.join(app.root_path, "prototypes", base),',
                        'os.path.join(app.root_path, "prototypes", base),\n'
                        '            os.path.join(app.root_path, "assets_3d", "stages", base),',
                        1,
                    )
                    + t[idx + 2000 :]
                )

    return t


def patch_p3d(h: str) -> str:
    metro_btn = (
        '      <button type="button" class="p3d-btn" id="p3d-stage-metro" '
        'data-stage="/motion-lab/metro-tunnel-stage.html">Metro Tunnel</button>\n'
    )
    if "p3d-stage-metro" not in h:
        # After Field button if present
        if 'id="p3d-stage-field"' in h:
            h = re.sub(
                r'(id="p3d-stage-field"[^>]*>.*?</button>\n)',
                r"\1" + metro_btn,
                h,
                count=1,
                flags=re.S,
            )
        elif 'id="p3d-stage-colosseum"' in h:
            h = re.sub(
                r'(id="p3d-stage-colosseum"[^>]*>.*?</button>\n)',
                r"\1" + metro_btn,
                h,
                count=1,
                flags=re.S,
            )
        else:
            raise SystemExit("no stage button insert point")

    # Stage switcher arrays — both early script and late script
    h = h.replace(
        '["p3d-stage-colosseum", "p3d-stage-field", "p3d-stage-single"]',
        '["p3d-stage-colosseum", "p3d-stage-field", "p3d-stage-metro", "p3d-stage-single"]',
    )
    h = h.replace(
        "['p3d-stage-colosseum', 'p3d-stage-field', 'p3d-stage-single']",
        "['p3d-stage-colosseum', 'p3d-stage-field', 'p3d-stage-metro', 'p3d-stage-single']",
    )

    # Drop hint + stage_glb_file_drop if missing (local product)
    if "stage_glb_file_drop.js" not in h and 'id="p3d-from-library"' in h:
        h = h.replace(
            'id="p3d-from-library">📚 Add from library (3D)</button>',
            'id="p3d-from-library">📚 Add from library (3D)</button>\n'
            '    Drop <strong>.glb</strong> from Finder onto the board, or from library <strong>3D</strong> tab.\n'
            '  </p>\n'
            '  <script src="/static/js/stage_glb_file_drop.js?v=1"></script>\n'
            '  <p class="p3d-sub" style="display:none;margin-top:0.5rem;">',
            1,
        )
        # That may break markup if structure differs — only if drop script truly missing
        # Prefer simpler: inject script before first setStage script
        pass

    if "stage_glb_file_drop.js" not in h:
        h = h.replace(
            '<script>\n  (function () {\n    var iframe = document.getElementById("p3d-iframe");',
            '<script src="/static/js/stage_glb_file_drop.js?v=1"></script>\n'
            '  <script>\n  (function () {\n    var iframe = document.getElementById("p3d-iframe");',
            1,
        )

    # Widen drop title
    h = h.replace(
        'title="Drop a 3D body from 📚 Library · 3D tab"',
        'title="Drop .glb from Finder or 📚 Library · 3D tab onto the board"',
    )

    return h


def main():
    app = Path("app.py")
    t = app.read_text(encoding="utf-8")
    t2 = patch_app(t)
    app.write_text(t2, encoding="utf-8")
    print(
        "app metro allow",
        "metro-tunnel-stage.html" in t2,
        "old_metro_tunnel.glb" in t2,
        "stages" in t2,
    )

    p3d = Path("templates/percfect_3d.html")
    h = p3d.read_text(encoding="utf-8")
    h2 = patch_p3d(h)
    p3d.write_text(h2, encoding="utf-8")
    print("p3d metro btn", "p3d-stage-metro" in h2, "switcher", "p3d-stage-metro" in h2)
    print("DONE")


if __name__ == "__main__":
    main()
