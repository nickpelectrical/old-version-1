#!/usr/bin/env python3
"""One-shot patch: multi-body Colosseum default + stage switcher on /3d."""
from pathlib import Path
import re


def main() -> None:
    app = Path("app.py")
    t = app.read_text(encoding="utf-8")
    if "_MOTION_LAB_ALLOW" not in t:
        raise SystemExit("MOTION_LAB_ALLOW not found")
    if "agent-field.html" not in t:
        for needle in ('"agent-hop-in.html",', '"agent-stage.html",'):
            if needle in t:
                t = t.replace(needle, needle + '\n    "agent-field.html",', 1)
                break
        else:
            raise SystemExit("no insert point for agent-field")
    if "shot_meshy6_multi.glb" not in t:
        for needle in ('"mclaren_765lt.glb",', '"meshy6_character.glb",'):
            if needle in t:
                t = t.replace(needle, needle + '\n    "shot_meshy6_multi.glb",', 1)
                break
    app.write_text(t, encoding="utf-8")
    print("allowlist ok", "agent-field.html" in app.read_text())

    p3d = Path("templates/percfect_3d.html")
    h = p3d.read_text(encoding="utf-8")
    if "p3d-stage-colosseum" not in h:
        new_actions = (
            '    <div class="p3d-actions">\n'
            '      <button type="button" class="p3d-btn p3d-btn-primary" id="p3d-stage-colosseum" '
            'data-stage="/motion-lab/colosseum-stage.html">Colosseum (multi)</button>\n'
            '      <button type="button" class="p3d-btn" id="p3d-stage-field" '
            'data-stage="/motion-lab/agent-field.html">Field (crew)</button>\n'
            '      <button type="button" class="p3d-btn" id="p3d-stage-single" '
            'data-stage="/motion-lab/agent-stage.html?glb=/motion-lab/meshy6_character.glb">Single body</button>\n'
            '      <a class="p3d-btn p3d-btn-primary" id="p3d-fullscreen" '
            'href="/motion-lab/colosseum-stage.html" target="_blank" rel="noopener">Full screen ↗</a>\n'
            '      <a class="p3d-btn" href="/studios/percfectcharacter">Characters</a>\n'
            '    </div>'
        )
        h2, n = re.subn(
            r'<div class="p3d-actions">.*?</div>\s*</header>',
            new_actions + "\n  </header>",
            h,
            count=1,
            flags=re.S,
        )
        if n != 1:
            # fallback: replace fullscreen link block only
            if 'id="p3d-fullscreen"' in h:
                h = h.replace(
                    '<div class="p3d-actions">',
                    new_actions + '\n    <!-- old actions removed -->\n    <div class="p3d-actions" hidden>',
                    1,
                )
            else:
                raise SystemExit(f"p3d-actions replace failed n={n}")
        else:
            h = h2

    h = h.replace('title="Percfect agent stage"', 'title="Percfect 3D board"')
    h2, n = re.subn(
        r'(id="p3d-iframe"[\s\S]{0,200}?src=")[^"]+(")',
        r'\1/motion-lab/colosseum-stage.html\2',
        h,
        count=1,
    )
    if n == 1:
        h = h2
    else:
        h = h.replace(
            'src="/motion-lab/agent-stage.html?glb=/motion-lab/meshy6_character.glb"',
            'src="/motion-lab/colosseum-stage.html"',
        )

    if "setStage" not in h:
        inject = (
            '\n  <script>\n'
            '  (function () {\n'
            '    var iframe = document.getElementById("p3d-iframe");\n'
            '    var fs = document.getElementById("p3d-fullscreen");\n'
            '    function setStage(url) {\n'
            '      if (!iframe || !url) return;\n'
            '      iframe.src = url;\n'
            '      if (fs) fs.href = url;\n'
            '    }\n'
            '    ["p3d-stage-colosseum", "p3d-stage-field", "p3d-stage-single"].forEach(function (id) {\n'
            '      var b = document.getElementById(id);\n'
            '      if (!b) return;\n'
            '      b.addEventListener("click", function () {\n'
            '        setStage(b.getAttribute("data-stage"));\n'
            '      });\n'
            '    });\n'
            '  })();\n'
            '  </script>\n'
        )
        if "<!-- ═══ Generate:" in h:
            h = h.replace("  <!-- ═══ Generate:", inject + "  <!-- ═══ Generate:", 1)
        elif "<section class=\"p3d-gen\"" in h:
            h = h.replace("<section class=\"p3d-gen\"", inject + "\n  <section class=\"p3d-gen\"", 1)
        else:
            h = h.replace("<section class="p3d-gen"", inject + "\n  <section class="p3d-gen"", 1)

    h = h.replace(
        "var currentStageBase = '/motion-lab/agent-stage.html';",
        "var currentStageBase = '/motion-lab/colosseum-stage.html';",
    )
    h = h.replace(
        "  markRosterActive(currentGlb);\n  applyStage({ forceReload: false });\n  loadConfig();",
        "  markRosterActive(currentGlb);\n  if (fullscreen && iframe && iframe.getAttribute('src')) {\n"
        "    fullscreen.href = iframe.getAttribute('src');\n  }\n  loadConfig();",
    )
    p3d.write_text(h, encoding="utf-8")
    print("p3d colosseum", "colosseum-stage" in h, "switcher", "p3d-stage-colosseum" in h)

    col = Path("prototypes/colosseum-stage.html")
    c = col.read_text(encoding="utf-8")
    if "const ROSTER" not in c:
        multi = (
            "// Multi-body sand roster (meshy6 clones)\n"
            "        const params = new URLSearchParams(location.search);\n"
            "        const pilotGlb = params.get('glb') || '/motion-lab/meshy6_character.glb';\n"
            "        const ROSTER = [\n"
            "            { id: 'pilot', label: 'Pilot', url: pilotGlb, x: 0, z: 0, h: 7 },\n"
            "            { id: 'meshy', label: 'Meshy-A', url: '/motion-lab/meshy6_character.glb', x: -10, z: 6, h: 6.5 },\n"
            "            { id: 'meshy2', label: 'Meshy-B', url: '/motion-lab/meshy6_character.glb', x: 10, z: 6, h: 6.5 },\n"
            "            { id: 'meshy3', label: 'Meshy-C', url: '/motion-lab/meshy6_character.glb', x: -8, z: -8, h: 6.2 },\n"
            "            { id: 'meshy4', label: 'Meshy-D', url: '/motion-lab/meshy6_character.glb', x: 8, z: -8, h: 6.2 },\n"
            "            { id: 'meshy5', label: 'Meshy-E', url: '/motion-lab/meshy6_character.glb', x: 0, z: 12, h: 6.2 },\n"
            "        ];\n"
            "        const loader = new GLTFLoader();\n"
            "        let loadedBodies = 0;\n"
            "        function loadOne(entry, makePilot) {\n"
            "            return new Promise((resolve) => {\n"
            "                loader.load(entry.url, (gltf) => {\n"
            "                    const char = gltf.scene;\n"
            "                    char.name = entry.id;\n"
            "                    plantCharacter(char, entry.h || 6.5);\n"
            "                    char.position.x = entry.x || 0;\n"
            "                    char.position.z = entry.z || 0;\n"
            "                    const box = new THREE.Box3().setFromObject(char);\n"
            "                    char.position.y -= box.min.y;\n"
            "                    char.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });\n"
            "                    scene.add(char);\n"
            "                    loadedBodies += 1;\n"
            "                    if (makePilot) {\n"
            "                        charRoot = char;\n"
            "                        charFloorY = char.position.y;\n"
            "                        setupAnims(gltf, char);\n"
            "                        camera.position.set(0, 14, 36);\n"
            "                        controls.target.set(0, 3.5, 0);\n"
            "                        controls.update();\n"
            "                    }\n"
            "                    if (moveHud) moveHud.textContent = `Colosseum · ${loadedBodies} bodies · pilot WASD / joystick`;\n"
            "                    resolve(true);\n"
            "                }, undefined, (err) => { console.warn('GLB skip', entry.id, err); resolve(false); });\n"
            "            });\n"
            "        }\n"
            "        (async () => {\n"
            "            await loadOne(ROSTER[0], true);\n"
            "            for (let i = 1; i < ROSTER.length; i++) await loadOne(ROSTER[i], false);\n"
            "        })();\n"
        )
        m = re.search(
            r"const glbUrl = new URLSearchParams\(location\.search\)[\s\S]*?(?=\n\s*// --- 6\.)",
            c,
        )
        if not m:
            m = re.search(
                r"const glbUrl = new URLSearchParams\(location\.search\)[\s\S]*?new GLTFLoader\(\)\.load\([\s\S]*?\n\s*\}\);",
                c,
            )
        if not m:
            raise SystemExit("colosseum single loader not found")
        c = c[: m.start()] + multi + c[m.end() :]
        c = c.replace("<title>Three.js Colosseum</title>", "<title>COLOSSEUM · multi-body</title>", 1)
        col.write_text(c, encoding="utf-8")
        print("colosseum multi ok")
    else:
        print("colosseum already multi")

    af = Path("prototypes/agent-field.html")
    if not af.exists():
        af.write_text(
            "<!DOCTYPE html>\n<html lang=\"en\"><head>\n"
            "<meta charset=\"UTF-8\"/><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"/>\n"
            "<title>Agent Field · multi crew</title>\n"
            "<style>body{margin:0;overflow:hidden;background:#0a1a12;color:#e8fff2;font-family:system-ui}"
            "canvas{display:block}#hud{position:fixed;top:.75rem;left:50%;transform:translateX(-50%);"
            "z-index:20;font-size:.7rem;color:#86efac;background:rgba(0,0,0,.55);border:1px solid rgba(0,255,136,.35);"
            "border-radius:99px;padding:.35rem .85rem}</style>\n"
            "<script type=\"importmap\">{\"imports\":{\"three\":\"https://unpkg.com/three@0.160.0/build/three.module.js\","
            "\"three/addons/\":\"https://unpkg.com/three@0.160.0/examples/jsm/\"}}</script>\n"
            "</head><body><div id=\"hud\">Field · multi crew</div>\n"
            "<script type=\"module\">\n"
            "import * as THREE from 'three';\n"
            "import { OrbitControls } from 'three/addons/controls/OrbitControls.js';\n"
            "import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';\n"
            "const scene=new THREE.Scene();scene.background=new THREE.Color(0x5ec8ff);\n"
            "const camera=new THREE.PerspectiveCamera(55,innerWidth/innerHeight,0.1,500);camera.position.set(0,12,28);\n"
            "const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setSize(innerWidth,innerHeight);document.body.appendChild(renderer.domElement);\n"
            "const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;\n"
            "scene.add(new THREE.HemisphereLight(0xffffff,0x3d6b2a,1));\n"
            "const grass=new THREE.Mesh(new THREE.CircleGeometry(40,64),new THREE.MeshStandardMaterial({color:0x3d9e3a}));\n"
            "grass.rotation.x=-Math.PI/2;scene.add(grass);\n"
            "const pilot=new URLSearchParams(location.search).get('glb')||'/motion-lab/meshy6_character.glb';\n"
            "const seats=[{url:pilot,x:0,z:0},{url:'/motion-lab/meshy6_character.glb',x:-6,z:2},"
            "{url:'/motion-lab/meshy6_character.glb',x:6,z:2},{url:'/motion-lab/meshy6_character.glb',x:-4,z:-5},"
            "{url:'/motion-lab/meshy6_character.glb',x:4,z:-5},{url:'/motion-lab/meshy6_character.glb',x:0,z:8}];\n"
            "const loader=new GLTFLoader();let n=0;const hud=document.getElementById('hud');\n"
            "async function loadSeat(s){return new Promise(r=>{loader.load(s.url,g=>{const char=g.scene;"
            "const box=new THREE.Box3().setFromObject(char);const size=box.getSize(new THREE.Vector3());"
            "char.scale.setScalar(1.8/Math.max(0.001,size.y));const b2=new THREE.Box3().setFromObject(char);"
            "char.position.y-=b2.min.y;char.position.x=s.x;char.position.z=s.z;scene.add(char);n++;"
            "hud.textContent='Field · '+n+' bodies';r();},undefined,()=>r());});}\n"
            "for (const s of seats) await loadSeat(s);\n"
            "function frame(){controls.update();renderer.render(scene,camera);requestAnimationFrame(frame);}requestAnimationFrame(frame);\n"
            "</script></body></html>\n",
            encoding="utf-8",
        )
        print("wrote agent-field")
    Path("static/motion-lab").mkdir(parents=True, exist_ok=True)
    Path("static/motion-lab/agent-field.html").write_text(af.read_text(encoding="utf-8"), encoding="utf-8")
    print("DONE")


if __name__ == "__main__":
    main()
