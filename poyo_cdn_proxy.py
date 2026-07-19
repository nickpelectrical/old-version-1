"""PoYo CDN GLB proxy — same-origin URLs for Three.js stage.

Wire (idempotent)::

    import poyo_cdn_proxy
    poyo_cdn_proxy.init_app(app)

Routes:
  GET /motion-lab/poyo-cdn/<task_id>.glb
  GET /motion-lab/poyo-cdn/<task_id>

Local file wins if present at static/motion-lab/poyo_{TASK}.glb
"""
from __future__ import annotations

import os
import re

import requests
from flask import Response, jsonify, send_from_directory

# Known recovered task ids (any valid PoYo task_id string also works)
KNOWN = {
    "HVJJMMENE81S5A8A",
    "XK66107KNAZF7C4L",
    "7M4JKNDUW52AZ3LI",
}

# When *.glb is gitignored on Render, map allowlisted mesh names → PoYo CDN task ids.
_GLB_CDN_FALLBACK = {
    "meshy6_character.glb": "HVJJMMENE81S5A8A",
    "shot_meshy6_multi.glb": "7M4JKNDUW52AZ3LI",
    "rigged_fighter.glb": "HVJJMMENE81S5A8A",
}


def init_app(app) -> None:
    if getattr(app, "_poyo_cdn_proxy_registered", False):
        return

    @app.route("/motion-lab/poyo-cdn/<task_id>.glb")
    @app.route("/motion-lab/poyo-cdn/<task_id>")
    def motion_lab_poyo_cdn_proxy(task_id: str):
        tid = re.sub(r"[^A-Za-z0-9]", "", (task_id or "").replace(".glb", ""))
        if not tid or len(tid) < 8:
            return jsonify({"error": "Bad task id."}), 404
        local_name = f"poyo_{tid}.glb"
        for rel in (
            os.path.join(app.root_path, "static", "motion-lab", local_name),
            os.path.join(app.root_path, "assets_3d", "characters", local_name),
            os.path.join(app.root_path, "static", "user_glb_characters", "nick_poyo_recover", f"{tid}_1.glb"),
        ):
            if os.path.isfile(rel):
                return send_from_directory(os.path.dirname(rel), os.path.basename(rel))
        cdn = f"https://cdn.doculator.org/3d/{tid}/{tid}_1.glb"
        try:
            r = requests.get(cdn, timeout=120)
            if not r.ok or len(r.content or b"") < 1024:
                return (
                    jsonify(
                        {
                            "error": f"CDN fetch failed HTTP {getattr(r, 'status_code', '?')}",
                            "cdn": cdn,
                            "hint": "PoYo CDN links expire ~24h — re-download from dashboard",
                        }
                    ),
                    502,
                )
            return Response(
                r.content,
                mimetype="model/gltf-binary",
                headers={
                    "Cache-Control": "public, max-age=3600",
                    "Content-Disposition": f'inline; filename="{local_name}"',
                },
            )
        except Exception as e:
            return jsonify({"error": f"CDN proxy error: {e}"}), 502

    # Exact routes beat /motion-lab/<path:filename> so missing local GLBs still resolve.
    @app.route("/motion-lab/meshy6_character.glb")
    def _glb_cdn_fallback_meshy6():
        return motion_lab_poyo_cdn_proxy("HVJJMMENE81S5A8A")

    @app.route("/motion-lab/shot_meshy6_multi.glb")
    def _glb_cdn_fallback_shot():
        return motion_lab_poyo_cdn_proxy("7M4JKNDUW52AZ3LI")

    @app.route("/motion-lab/rigged_fighter.glb")
    def _glb_cdn_fallback_rigged():
        return motion_lab_poyo_cdn_proxy("HVJJMMENE81S5A8A")

    app._poyo_cdn_proxy_registered = True
