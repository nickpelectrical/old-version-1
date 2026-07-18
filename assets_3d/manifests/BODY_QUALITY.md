# Body quality — Field / Colosseum (animated)

**Law:** Field seats need **rigged + walk** bodies, not archive/static meshes.

## LIVE NOW (walk / movement)

Use **`/motion-lab/poyo-cdn/<TASK_ID>.glb`** so Render serves local file **or** PoYo CDN.

| Task / file | Stage URL | Who |
|-------------|-----------|-----|
| `HVJJMMENE81S5A8A` | `/motion-lab/poyo-cdn/HVJJMMENE81S5A8A.glb` | Voltage |
| `XK66107KNAZF7C4L` | `/motion-lab/poyo-cdn/XK66107KNAZF7C4L.glb` | Ashley |
| `YX1Z4BUA0SEZRNFY` | `/motion-lab/poyo-cdn/YX1Z4BUA0SEZRNFY.glb` | Rook + Vanessa |
| `I3BP6MFFR8ISI63P` | `/motion-lab/poyo-cdn/I3BP6MFFR8ISI63P.glb` | Sal |
| `7M4JKNDUW52AZ3LI` | `/motion-lab/poyo-cdn/7M4JKNDUW52AZ3LI.glb` | Vex (shot multi) |
| `meshy6_placeholder` | `/motion-lab/meshy6_character.glb` | Rest of crew (walk + tint) |

### Local masters (your machine)

```
static/motion-lab/
  meshy6_character.glb          ← default walk body (ON Render)
  poyo_HVJJMMENE81S5A8A.glb     ← ~11MB recovered
  poyo_XK66107KNAZF7C4L.glb     ← ~15MB recovered
  shot_meshy6_multi.glb         ← ~12MB

assets_3d/characters/
  poyo_YX1Z4BUA0SEZRNFY_6/7/8.glb
  poyo_I3BP6MFFR8ISI63P_10.glb
  poyo_HVJJ… / poyo_XK66…
```

**Problem:** big GLBs are often **not in GitHub**, so Render 404s on bare `/motion-lab/poyo_….glb`.  
**Fix:** always use **`poyo-cdn/<task>`** (proxy falls back to CDN until files are on disk).

## DO NOT USE on crew (no agent walk / fucked geometry)

wolverine36*, character_textured*, character_base_wolverine*, known_360*, iron_man (prop).

## Movement stack

1. Meshy gen: `enable_rigging` + `enable_animation` (forced in `poyo_client`)  
2. GLB contains walk/idle **AnimationClips**  
3. `CharacterController` plays them when agent moves  
4. Optional extra pack: `attachMotionUrl` / `ATTACH_WALK_MOTION.md`
