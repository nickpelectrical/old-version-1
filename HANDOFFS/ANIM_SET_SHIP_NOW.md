# Ship now — Voltage + poyo_H 17-set (baked, keypress)

**Best reliable plan (2026-07-19):** use **per-character baked 17** you already have. Do **not** block on shared retarget until WebGL + upf-gti pass visually.

## What works

| Piece | Path |
|-------|------|
| Body + skeleton | `static/motion-lab/animated/poyo_H_idle.glb` |
| 17 clips | `static/motion-lab/animated/poyo_H_*.glb` |
| Manifest | `static/motion-lab/animated/manifest.json` |
| Key proof | `/static/motion-lab/controller.html` |
| Field | Voltage `anim_char: poyo_H` + controller keys |
| Retarget (later) | `retargeting.js` + `retarget_v2.html` (close other WebGL tabs first) |

## Keys (Field POV + controller.html)

WASD / arrows walk · Shift not required for run on Field yet · Space jump  
B punch · N heavy · K kick · L roundhouse · G block · Q dodge · C cast · T taunt · H hurt · X KO

## Local test

```bash
cd ~/percfectstudios && python3 app.py
# open Field /studios/3d/field or /motion-lab/agent-field.html
# OR open /static/motion-lab/controller.html → poyo_H
```

Needs **files on disk** (`animated/*.glb` gitignored). Live Render needs Supabase upload of **poyo_H only (17 files)** later.

## Shared-17 retarget (Phase 0 — optional)

1. Close all other 3D tabs  
2. Open only `http://localhost:5001/static/motion-lab/retarget_v2.html`  
3. If clean → then shared clip library; if broken → stay baked per char  

## Do not

- Upload 51 GLBs until Nick asks  
- Rely on SkeletonUtils.retargetClip for Meshy  
- Un-ignore all `**/*.glb` into git  
