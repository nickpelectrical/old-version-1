# Body quality — Field / Colosseum allowlist

**Law (Nick 2026-07-18):** only use **good** character GLBs on live boards.  
Fucked-up / incomplete / archive meshes stay in `assets_3d/characters/` for archive — **not** in `crew[].glb_url`.

## GOOD (allowed on Agent Field / Colosseum)

| File | URL | Status |
|------|-----|--------|
| `meshy6_placeholder.glb` | `/motion-lab/meshy6_character.glb` | **Default** — known-good Meshy-6 rig, walk/jump |
| `poyo_YX1Z4BUA0SEZRNFY_7.glb` | `/motion-lab/poyo_YX1Z4BUA0SEZRNFY_7.glb` | **Rook only** (Nick-approved) |

Everyone else: same meshy6 mesh + **unique `tint` + `force_tint: true`** so seats stay distinct without bad geometry.

## DO NOT USE on crew seats (archive / prop / warped risk)

| File | Why blocked |
|------|-------------|
| `wolverine36_mesh.glb` | offline_spin3d mesh — incomplete/warped risk |
| `wolverine36_mesh_textured.glb` | same |
| `character_base_wolverine_style.glb` | Desktop pack — not Field agent body |
| `character_textured_v1.glb` / `v2.glb` | Archive textured variants |
| `known_360_character.glb` + `_textured` | 360 pipeline neighbors — not agent rigs |
| `iron_man.glb` | Prop, not crew brain body |
| `poyo_HVJJMMENE81S5A8A.glb` | Unvetted PoYo — hold until Nick signs off |
| `poyo_XK66107KNAZF7C4L.glb` | Unvetted PoYo — hold |
| `poyo_I3BP6MFFR8ISI63P_10.glb` | Unvetted PoYo — hold |
| `poyo_YX1Z4BUA0SEZRNFY_6.glb` | Same batch as _7 but **not** Nick-approved |
| `poyo_YX1Z4BUA0SEZRNFY_8.glb` | Same batch as _7 but **not** Nick-approved |

## How to promote a body to GOOD

1. Nick visual OK on `/3d` or Field  
2. File lives under `assets_3d/characters/`  
3. Served via `/motion-lab/` allowlist  
4. Set **one** seat’s `glb_url` only  
5. Add row to GOOD table above  

Do **not** bulk-assign every file in `characters/`.
