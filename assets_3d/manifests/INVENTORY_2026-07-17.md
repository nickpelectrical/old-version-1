# 3D inventory after cleanup — 2026-07-17

## Masters (keep on disk)

**Live crew seats:** see `BODY_QUALITY.md` — only GOOD meshes go on Field.

### characters/
| File | Notes | Field? |
|------|--------|--------|
| meshy6_placeholder.glb | Default Agent Field / Rivals body | **GOOD** |
| poyo_YX1Z4BUA0SEZRNFY_7.glb | Rook (Nick-approved) | **GOOD · Rook only** |
| poyo_YX1Z4BUA0SEZRNFY_6 / _8 | Same batch — hold until signed off | no |
| poyo_HVJJ / XK66 / I3BP | Unvetted PoYo | no |
| character_base_wolverine_style.glb | Desktop Wolverine pack | **BLOCKED** |
| character_textured_v1.glb / v2.glb | Archive textured variants | **BLOCKED** |
| known_360_character.glb + _textured | 360 pipeline | **BLOCKED** |
| wolverine36_mesh.glb + _textured | offline_spin3d job | **BLOCKED** |
| iron_man.glb | Prop | **BLOCKED** (not crew) |

### stages/
| File | Notes |
|------|--------|
| old_metro_tunnel.glb | Environment |

### vehicles/
| File | Notes |
|------|--------|
| mclaren_765lt.glb | |
| ferrari_sf90.glb | |

## Website links
- `static/motion-lab/meshy6_character.glb` → master placeholder  
- `static/motion-lab/iron_man.glb`, `mclaren_765lt.glb`  
- `prototypes/meshy6_character.glb`  

## Quarantine (duplicates moved)
`~/DUPLICATES_SAFE_TO_DELETE/glb_cleanup_20260717/`  
See `MOVED_FROM.txt` inside.

## Left in place on purpose
- `known_characters/360_3d/*.glb` — still there as photo-pipeline neighbors; masters also in assets_3d  
  (optional second pass: symlink only)

## Apps not mixed into this folder
- Bridge: chat desktop only  
- MY GROK: local app only  
- Agent tools: edit code; don’t store product GLBs outside assets_3d  
