# app.py patch notes — Agent Field (public + allowlist + assets_3d)

Local `app.py` already has these; if Render main is older, ensure:

## 1. Allowlist includes agent-field.html + crew GLBs

```python
_MOTION_LAB_ALLOW = frozenset({
    "stage-board.html",
    "agent-stage.html",
    "agent-hop-in.html",
    "agent-field.html",
    "colosseum-stage.html",
    "spin-studio.html",
    "rivals-stage.html",
    "meshy6_character.glb",
    "rigged_fighter.glb",
    "iron_man.glb",
    "mclaren_765lt.glb",
    "shot_meshy6_multi.glb",
    "poyo_HVJJMMENE81S5A8A.glb",
    "poyo_XK66107KNAZF7C4L.glb",
    "poyo_I3BP6MFFR8ISI63P_10.glb",
    "poyo_YX1Z4BUA0SEZRNFY_6.glb",
    "poyo_YX1Z4BUA0SEZRNFY_7.glb",
    "poyo_YX1Z4BUA0SEZRNFY_8.glb",
    "known_360_character.glb",
    "known_360_character_textured.glb",
    "character_textured_v1.glb",
    "character_textured_v2.glb",
    "character_base_wolverine_style.glb",
    "wolverine36_mesh.glb",
    "wolverine36_mesh_textured.glb",
})
```

## 2. `/motion-lab/<path>` prefers prototypes for HTML stages; also search assets_3d/characters

```python
@app.route("/motion-lab/<path:filename>")
def motion_lab_assets(filename):
    base = os.path.basename(filename or "")
    if base not in _MOTION_LAB_ALLOW:
        return jsonify({"error": "Not found."}), 404
    _html_prefer_proto = base.endswith(".html") and base in (
        "agent-field.html",
        "colosseum-stage.html",
        "agent-stage.html",
        "stage-board.html",
    )
    search = (
        [
            os.path.join(app.root_path, "prototypes", base),
            os.path.join(app.root_path, "static", "motion-lab", base),
            os.path.join(app.root_path, "assets_3d", "characters", base),
        ]
        if _html_prefer_proto
        else [
            os.path.join(app.root_path, "static", "motion-lab", base),
            os.path.join(app.root_path, "prototypes", base),
            os.path.join(app.root_path, "assets_3d", "characters", base),
        ]
    )
    for rel in search:
        if os.path.isfile(rel):
            return send_from_directory(os.path.dirname(rel), base)
    ...
```

## 3. Public Field routes (no admin gate)

```python
@app.route("/studios/3d/field")
@app.route("/studios/3d/crew")
def agent_field_page():
    path = os.path.join(app.root_path, "prototypes", "agent-field.html")
    if not os.path.isfile(path):
        abort(404)
    return send_from_directory(os.path.join(app.root_path, "prototypes"), "agent-field.html")
```

## 4. Static config path (WhiteNoise)

After this commit:
- `/static/data/agent_field_config.json`
- `/static/js/rivals/agent_field_config.json`
- `/motion-lab/agent-field.html` (prototypes preferred; static/motion-lab copy for WhiteNoise)

Fallback crew is **built into** `agent-field.html` so board is never empty if config 404s.

Binary GLBs skipped (use live meshy6 + allowlisted files already on disk).
