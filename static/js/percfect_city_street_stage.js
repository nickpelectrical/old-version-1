/**
 * Percfect City Street 3D stage shell
 * -----------------------------------
 * Real world-space stage (floor Y=0 + transparent grid) with a photo-mapped
 * environment: asphalt floor, left/right building walls, far skyline plane.
 *
 * This is NOT flat BG compositing — characters use world (x,y,z).
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const DEFAULT_STAGE_URL = '/static/stage/city_street_stage.json';
const DEFAULT_TEX = '/static/stage/backgrounds/city_street_day.jpg';

function defaultStage() {
  return {
    version: 1,
    type: '3d_stage',
    id: 'city_street_day',
    world: {
      up: [0, 1, 0],
      floor_y: 0,
      grid: { spacing: 1.0, extent_x: 16, extent_z: 28, show_axes: true, opacity: 0.38 },
    },
    camera: {
      fov_deg: 48,
      position: [0, 2.2, 11],
      target: [0, 1.0, -2],
      near: 0.1,
      far: 120,
    },
    environment: {
      kind: 'photo_shell',
      texture: DEFAULT_TEX,
      shell: { width: 16, depth: 28, height: 10, open_front: true },
      crops: {
        floor: { u0: 0.0, v0: 0.0, u1: 1.0, v1: 0.52 },
        left: { u0: 0.0, v0: 0.22, u1: 0.38, v1: 0.95 },
        right: { u0: 0.62, v0: 0.22, u1: 1.0, v1: 0.95 },
        back: { u0: 0.12, v0: 0.38, u1: 0.88, v1: 1.0 },
      },
      fog: { color: '#8eb4d4', near: 14, far: 48 },
      sky: '#a8c8e0',
    },
    calibration_source: 'manual',
  };
}

/** Crop a region of an HTMLImageElement into a Three.js Texture (sRGB). */
function cropToTexture(img, crop, THREE_NS = THREE) {
  const { u0, v0, u1, v1 } = crop;
  const sx = Math.floor(u0 * img.naturalWidth);
  const sy = Math.floor((1 - v1) * img.naturalHeight);
  const sw = Math.max(1, Math.floor((u1 - u0) * img.naturalWidth));
  const sh = Math.max(1, Math.floor((v1 - v0) * img.naturalHeight));

  const canvas = document.createElement('canvas');
  canvas.width = sw;
  canvas.height = sh;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh);

  const tex = new THREE_NS.CanvasTexture(canvas);
  tex.colorSpace = THREE_NS.SRGBColorSpace;
  tex.wrapS = THREE_NS.ClampToEdgeWrapping;
  tex.wrapT = THREE_NS.ClampToEdgeWrapping;
  tex.anisotropy = 8;
  return tex;
}

function loadImage(url) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Failed to load stage texture: ${url}`));
    img.src = url;
  });
}

/**
 * Build photo-mapped shell: floor + L/R walls + back wall.
 * @returns {THREE.Group}
 */
export function buildPhotoShell(THREE_NS, img, stage) {
  const env = stage.environment || {};
  const shell = env.shell || { width: 16, depth: 28, height: 10 };
  const crops = env.crops || {};
  const W = shell.width ?? 16;
  const D = shell.depth ?? 28;
  const H = shell.height ?? 10;
  const floorY = stage.world?.floor_y ?? 0;

  const group = new THREE_NS.Group();
  group.name = 'city_street_backdrop';

  // BACKDROP + GROUND (virtual-set) — do NOT box-crop a perspective photo.
  // The whole uncropped photo stands up as one backdrop plane; the character
  // stands on a plain ground plane in front of it. See percfect-3d-stage skill.
  const tex = new THREE_NS.Texture(img);
  tex.needsUpdate = true;
  if (THREE_NS.SRGBColorSpace) tex.colorSpace = THREE_NS.SRGBColorSpace;

  const aspect = (img.naturalWidth || img.width || 768) / (img.naturalHeight || img.height || 512);
  const backWidth = Math.max(W * 2.2, 34);
  const backHeight = backWidth / aspect;
  const backZ = -D / 2;

  const backdrop = new THREE_NS.Mesh(
    new THREE_NS.PlaneGeometry(backWidth, backHeight),
    new THREE_NS.MeshBasicMaterial({ map: tex, toneMapped: false, fog: false }),
  );
  // Sit the photo so its horizon (~vertical middle) lands near camera eye level.
  backdrop.position.set(0, floorY + backHeight * 0.14, backZ);
  backdrop.name = 'stage_backdrop';
  group.add(backdrop);

  // GROUND — plain asphalt the character stands on (NOT a warped photo crop).
  const groundDepth = D + 10;
  const ground = new THREE_NS.Mesh(
    new THREE_NS.PlaneGeometry(backWidth, groundDepth),
    new THREE_NS.MeshStandardMaterial({ color: 0x2b2d33, roughness: 0.94, metalness: 0.04 }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, floorY, backZ + groundDepth / 2);
  ground.receiveShadow = true;
  ground.name = 'stage_ground';
  group.add(ground);

  group.userData = { width: backWidth, depth: groundDepth, height: backHeight, backZ, floorY };
  return group;
}

export function buildWorldGrid(THREE_NS, stage) {
  const g = stage.world?.grid || {};
  const extentX = g.extent_x ?? 16;
  const extentZ = g.extent_z ?? 28;
  const size = Math.max(extentX, extentZ);
  const spacing = g.spacing ?? 1;
  const divisions = Math.max(8, Math.round(size / spacing));
  const floorY = stage.world?.floor_y ?? 0;

  const group = new THREE_NS.Group();
  group.name = 'stage_world_grid';

  const grid = new THREE_NS.GridHelper(size, divisions, 0x00ff88, 0x004422);
  if (Array.isArray(grid.material)) {
    grid.material.forEach((m) => {
      m.opacity = g.opacity ?? 0.38;
      m.transparent = true;
      m.depthWrite = false;
    });
  } else {
    grid.material.opacity = g.opacity ?? 0.38;
    grid.material.transparent = true;
    grid.material.depthWrite = false;
  }
  grid.position.y = floorY + 0.02;
  group.add(grid);

  if (g.show_axes !== false) {
    const axes = new THREE_NS.AxesHelper(Math.min(3, size * 0.2));
    axes.position.y = floorY + 0.04;
    group.add(axes);
  }

  return group;
}

/**
 * Mount a full city-street 3D stage on a canvas.
 * @returns API { dispose, resize, getStage, scene, camera, controls, shell, setGridVisible }
 */
export async function createCityStreetStage(canvas, options = {}) {
  if (!canvas) throw new Error('canvas required');

  let stage = defaultStage();
  const stageUrl = options.stageUrl || DEFAULT_STAGE_URL;
  try {
    const res = await fetch(stageUrl, { credentials: 'same-origin' });
    if (res.ok) stage = { ...defaultStage(), ...(await res.json()) };
  } catch (_) {
    /* use defaults */
  }
  if (options.stage) stage = { ...stage, ...options.stage };

  const texUrl = options.textureUrl || stage.environment?.texture || DEFAULT_TEX;
  const img = await loadImage(texUrl);

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const skyHex = stage.environment?.sky || '#a8c8e0';
  const fogCfg = stage.environment?.fog || { color: skyHex, near: 14, far: 48 };

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(skyHex);
  scene.fog = new THREE.Fog(new THREE.Color(fogCfg.color || skyHex), fogCfg.near ?? 14, fogCfg.far ?? 48);

  const cam = stage.camera || {};
  const camera = new THREE.PerspectiveCamera(
    cam.fov_deg ?? 48,
    1,
    cam.near ?? 0.1,
    cam.far ?? 120,
  );
  camera.position.fromArray(cam.position || [0, 2.2, 11]);

  const controls = new OrbitControls(camera, canvas);
  controls.target.fromArray(cam.target || [0, 1, -2]);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI * 0.49;
  controls.minDistance = 2;
  controls.maxDistance = 40;
  controls.update();

  // Daylight rig matching sunny street plate
  scene.add(new THREE.AmbientLight(0xffffff, 0.55));
  const sun = new THREE.DirectionalLight(0xfff2dd, 1.15);
  sun.position.set(6, 14, 4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.camera.near = 0.5;
  sun.shadow.camera.far = 50;
  sun.shadow.camera.left = -18;
  sun.shadow.camera.right = 18;
  sun.shadow.camera.top = 18;
  sun.shadow.camera.bottom = -18;
  scene.add(sun);
  scene.add(new THREE.HemisphereLight(0xb8d4f0, 0x4a4035, 0.5));
  const rim = new THREE.DirectionalLight(0x88aacc, 0.35);
  rim.position.set(-8, 3, -6);
  scene.add(rim);

  const shell = buildPhotoShell(THREE, img, stage);
  scene.add(shell);

  const gridGroup = buildWorldGrid(THREE, stage);
  scene.add(gridGroup);

  // Character placement marker at origin (feet on floor)
  const markGeo = new THREE.RingGeometry(0.35, 0.42, 32);
  const markMat = new THREE.MeshBasicMaterial({
    color: 0x00ff88,
    transparent: true,
    opacity: 0.85,
    side: THREE.DoubleSide,
  });
  const mark = new THREE.Mesh(markGeo, markMat);
  mark.rotation.x = -Math.PI / 2;
  mark.position.y = (stage.world?.floor_y ?? 0) + 0.03;
  mark.name = 'origin_feet_mark';
  scene.add(mark);

  function resize() {
    const w = Math.max(1, canvas.clientWidth || canvas.parentElement?.clientWidth || 800);
    const h = Math.max(1, canvas.clientHeight || canvas.parentElement?.clientHeight || 480);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  let animId = 0;
  let running = true;
  function tick() {
    if (!running) return;
    animId = requestAnimationFrame(tick);
    controls.update();
    renderer.render(scene, camera);
  }

  resize();
  tick();

  return {
    scene,
    camera,
    controls,
    renderer,
    shell,
    gridGroup,
    stage,
    getStage: () => stage,
    setGridVisible(on) {
      gridGroup.visible = !!on;
    },
    setShellVisible(on) {
      shell.visible = !!on;
    },
    resize,
    dispose() {
      running = false;
      cancelAnimationFrame(animId);
      controls.dispose();
      renderer.dispose();
    },
  };
}

export { defaultStage, DEFAULT_STAGE_URL, DEFAULT_TEX };
