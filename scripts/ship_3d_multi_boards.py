#!/usr/bin/env python3
"""One-shot patch: multi-body Colosseum default + stage switcher on /3d."""
from pathlib import Path
import re


def main() -> None:
    # --- app.py allowlist ---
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

    # --- percfect_3d.html ---
    p3d = Path("templates/percfect_3d.html")
    h = p3d.read_text(encoding="utf-8")
    if "p3d-stage-colosseum" not in h:
        new_actions = """    <div class=\"p3d-actions\">
      <button type=\"button\" class=\"p3d-btn p3d-btn-primary\" id=\"p3d-stage-colosseum\" data-stage=\"/motion-lab/colosseum-stage.html\">Colosseum (multi)</button>
      <button type=\"button\" class=\"p3d-btn\" id=\"p3d-stage-field\" data-stage=\"/motion-lab/agent-field.html\">Field (crew)</button>
      <button type=\"button\" class=\"p3d-btn\" id=\"p3d-stage-single\" data-stage=\"/motion-lab/agent-stage.html?glb=/motion-lab/meshy6_character.glb\">Single body</button>
      <a class=\"p3d-btn p3d-btn-primary\" id=\"p3d-fullscreen\" href=\"/motion-lab/colosseum-stage.html\" target=\"_blank\" rel=\"noopener\">Full screen ↗</a>
      <a class=\"p3d-btn\" href=\"/studios/percfectcharacter\">Characters</a>
    </div>"""
        h2, n = re.subn(
            r'<div class=\"p3d-actions\">.*?</div>\\s*</header>',
            new_actions + "\\n  </header>",
            h,
            count=1,
            flags=re.S,
        )
        if n != 1:
            raise SystemExit(f"p3d-actions replace failed n={n}")
        h = h2
    h = h.replace('title=\"Percfect agent stage\"', 'title=\"Percfect 3D board\"')
    h = re.sub(
        r'(id=\"p3d-iframe\"[^>]*src=\")[^"]+(\")',
        r'\\1/motion-lab/colosseum-stage.html\\2',
        h,
        count=1,
    )
    if 'src=\"/motion-lab/colosseum-stage.html\"' not in h:
        h = re.sub(
            r'(id=\"p3d-iframe\"[\\s\\S]*?src=\")[^"]+(\")',
            r'\\1/motion-lab/colosseum-stage.html\\2',
            h,
            count=1,
        )
    if "setStage" not in h:
        inject = """
  <script>
  (function () {
    var iframe = document.getElementById(\"p3d-iframe\");
    var fs = document.getElementById(\"p3d-fullscreen\");
    function setStage(url) {
      if (!iframe || !url) return;
      iframe.src = url;
      if (fs) fs.href = url;
    }
    [\"p3d-stage-colosseum\", \"p3d-stage-field\", \"p3d-stage-single\"].forEach(function (id) {
      var b = document.getElementById(id);
      if (!b) return;
      b.addEventListener(\"click\", function () {
        setStage(b.getAttribute(\"data-stage\"));
      });
    });
  })();
  </script>
"""
        if "<!-- ═══ Generate:" in h:
            h = h.replace(
                "  <!-- ═══ Generate:",
                inject + "\\n  <!-- ═══ Generate:",
                1,
            )
        else:
            h = h.replace("</div>\\n\\n  <section", "</div>\\n" + inject + "\\n  <section", 1)
    h = h.replace(
        "var currentStageBase = '/motion-lab/agent-stage.html';",
        "var currentStageBase = '/motion-lab/colosseum-stage.html';",
    )
    h = h.replace(
        "  markRosterActive(currentGlb);\\n  applyStage({ forceReload: false });\\n  loadConfig();",
        "  markRosterActive(currentGlb);\\n  if (fullscreen && iframe && iframe.getAttribute('src')) {\\n    fullscreen.href = iframe.getAttribute('src');\\n  }\\n  loadConfig();",
    )
    p3d.write_text(h, encoding="utf-8")
    print("p3d", "colosseum-stage" in h, "switcher", "p3d-stage-colosseum" in h)

    # --- colosseum multi ROSTER ---
    col = Path("prototypes/colosseum-stage.html")
    c = col.read_text(encoding="utf-8")
    if "const ROSTER" not in c:
        multi = """// Multi-body sand roster (meshy6 clones)
        const params = new URLSearchParams(location.search);
        const pilotGlb = params.get('glb') || '/motion-lab/meshy6_character.glb';
        const ROSTER = [
            { id: 'pilot', label: 'Pilot', url: pilotGlb, x: 0, z: 0, h: 7 },
            { id: 'meshy', label: 'Meshy-A', url: '/motion-lab/meshy6_character.glb', x: -10, z: 6, h: 6.5 },
            { id: 'meshy2', label: 'Meshy-B', url: '/motion-lab/meshy6_character.glb', x: 10, z: 6, h: 6.5 },
            { id: 'meshy3', label: 'Meshy-C', url: '/motion-lab/meshy6_character.glb', x: -8, z: -8, h: 6.2 },
            { id: 'meshy4', label: 'Meshy-D', url: '/motion-lab/meshy6_character.glb', x: 8, z: -8, h: 6.2 },
            { id: 'meshy5', label: 'Meshy-E', url: '/motion-lab/meshy6_character.glb', x: 0, z: 12, h: 6.2 },
        ];
        const loader = new GLTFLoader();
        let loadedBodies = 0;
        function loadOne(entry, makePilot) {
            return new Promise((resolve) => {
                loader.load(entry.url, (gltf) => {
                    const char = gltf.scene;
                    char.name = entry.id;
                    plantCharacter(char, entry.h || 6.5);
                    char.position.x = entry.x || 0;
                    char.position.z = entry.z || 0;
                    const box = new THREE.Box3().setFromObject(char);
                    char.position.y -= box.min.y;
                    char.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
                    scene.add(char);
                    loadedBodies += 1;
                    if (makePilot) {
                        charRoot = char;
                        charFloorY = char.position.y;
                        setupAnims(gltf, char);
                        camera.position.set(0, 14, 36);
                        controls.target.set(0, 3.5, 0);
                        controls.update();
                    }
                    if (moveHud) moveHud.textContent = `Colosseum · ${loadedBodies} bodies · pilot WASD / joystick`;
                    resolve(true);
                }, undefined, (err) => { console.warn('GLB skip', entry.id, err); resolve(false); });
            });
        }
        (async () => {
            await loadOne(ROSTER[0], true);
            for (let i = 1; i < ROSTER.length; i++) await loadOne(ROSTER[i], false);
        })();
"""
        m = re.search(
            r"const glbUrl = new URLSearchParams\\(location\\.search\\)[\\s\\S]*?(?=\\n\\s*// --- 6\\.)",
            c,
        )
        if not m:
            m = re.search(
                r"const glbUrl = new URLSearchParams\\(location\\.search\\)[\\s\\S]*?new GLTFLoader\\(\\)\\.load\\([\\s\\S]*?\\n\\s*\\}\\);",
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
            """<!DOCTYPE html>
<html lang=\"en\"><head>
<meta charset=\"UTF-8\"/><meta name=\"viewport\" content=\"width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no\"/>
<title>Agent Field · multi crew</title>
<style>body{margin:0;overflow:hidden;background:#0a1a12;font-family:system-ui,sans-serif;color:#e8fff2}canvas{display:block;touch-action:none}#hud{position:fixed;top:.75rem;left:50%;transform:translateX(-50%);z-index:20;font-size:.7rem;letter-spacing:.06em;text-transform:uppercase;color:#86efac;background:rgba(0,0,0,.55);border:1px solid rgba(0,255,136,.35);border-radius:99px;padding:.35rem .85rem;pointer-events:none}</style>
<script type=\"importmap\">{\"imports\":{\"three\":\"https://unpkg.com/three@0.160.0/build/three.module.js\",\"three/addons/\":\"https://unpkg.com/three@0.160.0/examples/jsm/\"}}</script>
</head><body>
<div id=\"hud\">Field · multi crew · WASD pilot</div>
<script type=\"module\">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const scene=new THREE.Scene();scene.background=new THREE.Color(0x5ec8ff);
const camera=new THREE.PerspectiveCamera(55,innerWidth/innerHeight,0.1,500);camera.position.set(0,12,28);
const renderer=new THREE.WebGLRenderer({antialias:true});renderer.setSize(innerWidth,innerHeight);document.body.appendChild(renderer.domElement);
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;
scene.add(new THREE.HemisphereLight(0xffffff,0x3d6b2a,1));
const grass=new THREE.Mesh(new THREE.CircleGeometry(40,64),new THREE.MeshStandardMaterial({color:0x3d9e3a}));
grass.rotation.x=-Math.PI/2;scene.add(grass);
const pilotGlb=new URLSearchParams(location.search).get('glb')||'/motion-lab/meshy6_character.glb';
const seats=[{url:pilotGlb,x:0,z:0},{url:'/motion-lab/meshy6_character.glb',x:-6,z:2},{url:'/motion-lab/meshy6_character.glb',x:6,z:2},{url:'/motion-lab/meshy6_character.glb',x:-4,z:-5},{url:'/motion-lab/meshy6_character.glb',x:4,z:-5},{url:'/motion-lab/meshy6_character.glb',x:0,z:8}];
const loader=new GLTFLoader();let n=0;const hud=document.getElementById('hud');
async function loadSeat(s){return new Promise(r=>{loader.load(s.url,g=>{const char=g.scene;const box=new THREE.Box3().setFromObject(char);const size=box.getSize(new THREE.Vector3());char.scale.setScalar(1.8/Math.max(0.001,size.y));const b2=new THREE.Box3().setFromObject(char);char.position.y-=b2.min.y;char.position.x=s.x;char.position.z=s.z;scene.add(char);n++;hud.textContent='Field · '+n+' bodies';r();},undefined,()=>r());});}
for (const s of seats) await loadSeat(s);
function frame(){controls.update();renderer.render(scene,camera);requestAnimationFrame(frame);}requestAnimationFrame(frame);
</script></body></html>
""",
            encoding="utf-8",
        )
        print("wrote agent-field")
    Path("static/motion-lab").mkdir(parents=True, exist_ok=True)
    Path("static/motion-lab/agent-field.html").write_text(
        af.read_text(encoding="utf-8"), encoding="utf-8"
    )
    print("DONE")


if __name__ == "__main__":
    main()
