"""PoYo CDN GLB proxy for stage. Wire: import poyo_cdn_proxy; poyo_cdn_proxy.init_app(app)"""
from flask import Response, jsonify, send_from_directory
import os, re, requests

_TASKS = {
    "poyo_HVJJMMENE81S5A8A.glb": "HVJJMMENE81S5A8A",
    "poyo_XK66107KNAZF7C4L.glb": "XK66107KNAZF7C4L",
}


def init_app(app):
    # Idempotent: skip if app.py (or a prior init) already registered this endpoint
    if "motion_lab_poyo_cdn_proxy" in getattr(app, "view_functions", {}):
        return

    @app.route("/motion-lab/poyo-cdn/<task_id>.glb")
    @app.route("/motion-lab/poyo-cdn/<task_id>")
    def motion_lab_poyo_cdn_proxy(task_id):
        tid = re.sub(r"[^A-Za-z0-9]", "", (task_id or "").replace(".glb", ""))
        if not tid or len(tid) < 8:
            return jsonify({"error": "Bad task id."}), 404
        local_name = f"poyo_{tid}.glb"
        for rel in (
            os.path.join(app.root_path, "static", "motion-lab", local_name),
            os.path.join(app.root_path, "assets_3d", "characters", local_name),
        ):
            if os.path.isfile(rel):
                return send_from_directory(os.path.dirname(rel), local_name)
        cdn = f"https://cdn.doculator.org/3d/{tid}/{tid}_1.glb"
        try:
            r = requests.get(cdn, timeout=120)
            if not r.ok or len(r.content or b"") < 1024:
                return jsonify({"error": f"CDN fetch failed HTTP {r.status_code}"}), 502
            return Response(
                r.content,
                mimetype="model/gltf-binary",
                headers={"Cache-Control": "public, max-age=3600"},
            )
        except Exception as e:
            return jsonify({"error": str(e)}), 502
