# Attach a walking skeleton to a character

## What you have

| Asset | What it is |
|-------|------------|
| **Character GLB** | Skinned mesh + skeleton (bones) + optional baked clips |
| **Skeleton walk GLB** | Usually a rig with an **AnimationClip** that moves bones over time (walk cycle) |

These are **not** magically one file. The walk motion has to be **bound** (or **retargeted**) onto the character’s bones.

## How Percfect does it

`CharacterController` (`static/js/rivals/character_controller.js`):

1. **Load character** → `attachGltf(characterGltf)`  
   - Uses clips **inside** that GLB if Meshy baked walk/idle.
2. **Optional motion pack** → `attachMotionGltf(walkGltf)` or `attachMotionUrl(url, GLTFLoader)`  
   - Loads the skeleton-walk GLB’s animations  
   - Maps bone names (Mixamo ↔ Meshy aliases)  
   - Uses Three.js `SkeletonUtils.retargetClip` when rigs differ  
   - Registers clips as `walk` / `idle` / etc.  
3. **When the agent moves** → controller plays the `walk` clip (real bone animation).

### Console / Field API

```js
// After a character is loaded on Field:
const a = window.__AGENT_FIELD__._agents.find(x => x.meta.id === 'rook');
await a.controller.attachMotionUrl(
  '/motion-lab/YOUR_WALK_SKELETON.glb',
  (await import('three/addons/loaders/GLTFLoader.js')).GLTFLoader
);
console.log(a.controller.clipsPresent); // { walk: true, idle: true, ... }
```

Or from a preloaded gltf:

```js
a.controller.attachMotionGltf(walkGltf);
```

## Requirements for a good attach

1. **Both need humanoid skeletons** (hips, spine, legs, arms).  
2. **Bone names** should be mappable (Mixamo `mixamorigHips` ↔ Meshy `Hips` / `Pelvis` — we fuzzy-map).  
3. Prefer **same T-pose rest pose** when exporting the walk pack.  
4. Walk pack should contain **AnimationClips** (not only a posed mesh).

### If retarget fails

- Export walk from Mixamo as **FBX/GLB Without Skin** or **With Skin** but same skeleton as character.  
- Or re-generate the character on Meshy with **enable_animation / rigging ON** so walk is **already inside** the character GLB (no second file).

## Product paths (Percfect)

| Goal | Path |
|------|------|
| Character already has walk | PoYo Meshy-6 with `enable_rigging` + `enable_animation` (default in our client) |
| Separate walk skeleton | Put GLB under `assets_3d/` / allowlist → `attachMotionUrl` |
| 2D video → character | `motion_retarget.py` (sprite/cutout path — different from 3D bone retarget) |

## Mental model

```
[Walk skeleton GLB]  --clips-->  retargetClip  --tracks-->  [Character skeleton]
                                      ^
                              bone name map
```

The mesh follows the bones. You don’t “glue” two meshes; you **drive the character bones with the walk tracks**.
