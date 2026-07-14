---
name: percfect-3d-stage
description: >
  How to build PercfectAI 3D stages from a photo the RIGHT way. Use when Nick says
  3D stage, city street stage, background maker, stage-board, photo backdrop, put a
  character in a scene, or runs /percfect-3d-stage. Read this BEFORE touching
  static/js/percfect_city_street_stage.js or any stage renderer.
---

# Percfect 3D Stage — photo-to-stage the RIGHT way

**Lane:** 3D / game stages · **Handoff:** `HANDOFFS/11_3D_GAME_WORKSTREAM.md`
**Files:** `static/js/percfect_city_street_stage.js`, `static/stage/*.json`,
`static/stage/backgrounds/*.jpg`, `prototypes/city-street-stage.html`

## THE #1 RULE — do NOT box-crop a perspective photo (this is the bug)
A normal street photo (e.g. `city_street_day.jpg`) already has **one-point
perspective baked in** — the road recedes, the buildings angle toward a vanishing
point. If you crop slices of it and map them onto the flat **floor + left wall +
right wall + back wall of a 3D box**, you apply perspective a SECOND time and it
looks warped, sheared, and wrong. **Never build a stage this way.** Delete any
`crops` / `floor+left+right+back plane` box-shell code.

## THE RIGHT TECHNIQUE — backdrop + matched ground (virtual set)
To put a character INTO a perspective street shot:
1. **Backdrop:** stand the WHOLE uncropped photo up on ONE big vertical plane at
   the back of the scene. `MeshBasicMaterial`, `fog:false`, `toneMapped:false` so
   the city stays crisp. Size it to the image aspect ratio. Place it so the photo's
   horizon (~vertical middle) sits near camera eye level.
2. **Ground:** a plain asphalt plane at `Y = floor_y` (solid dark color, roughness
   ~0.94 — NOT a photo crop) running from the backdrop base forward past the camera.
   The character stands on THIS, at world origin, feet at Y=0.
3. **Camera:** low, roughly street eye-level, looking slightly toward the backdrop
   so the ground meets the photo's road line. Match `camera.position` /
   `controls.target` to the plate's angle.
4. Keep the world grid (Y=0) + feet marker for alignment. Character GLB loads at
   origin, feet on the ground plane.

## Reference implementation (drop-in for buildPhotoShell)
```js
export function buildPhotoShell(THREE_NS, img, stage) {
  const env = stage.environment || {};
  const shell = env.shell || { width: 16, depth: 28 };
  const D = shell.depth ?? 28;
  const floorY = stage.world?.floor_y ?? 0;
  const group = new THREE_NS.Group();
  group.name = 'city_street_backdrop';

  const tex = new THREE_NS.Texture(img);
  tex.needsUpdate = true;
  if (THREE_NS.SRGBColorSpace) tex.colorSpace = THREE_NS.SRGBColorSpace;

  const aspect = (img.naturalWidth || 768) / (img.naturalHeight || 512);
  const backWidth = Math.max((shell.width ?? 16) * 2.2, 34);
  const backHeight = backWidth / aspect;
  const backZ = -D / 2;

  const backdrop = new THREE_NS.Mesh(
    new THREE_NS.PlaneGeometry(backWidth, backHeight),
    new THREE_NS.MeshBasicMaterial({ map: tex, toneMapped: false, fog: false }),
  );
  backdrop.position.set(0, floorY + backHeight * 0.14, backZ); // horizon ~ eye level
  group.add(backdrop);

  const ground = new THREE_NS.Mesh(
    new THREE_NS.PlaneGeometry(backWidth, D + 10),
    new THREE_NS.MeshStandardMaterial({ color: 0x2b2d33, roughness: 0.94, metalness: 0.04 }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, floorY, backZ + (D + 10) / 2);
  ground.receiveShadow = true;
  group.add(ground);

  group.userData = { width: backWidth, depth: D + 10, backZ, floorY };
  return group;
}
```
Then remove the now-unused `cropToTexture` box crops. Tune `backHeight * 0.14` and
`camera` until the character's feet meet the road and the skyline sits behind.

## Rules
- PRs only, VP (Claude) reviews, CHANGELOG entry. Never touch the blocklist.
- Heavy 3D only on the dedicated `/studios/3d-games` subpage (page-weight rule).
- One dev in this file at a time — coordinate on the Conductor board, don't overwrite.
