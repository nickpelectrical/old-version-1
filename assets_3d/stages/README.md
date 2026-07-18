# Stage environments

| File | Area |
|------|------|
| `old_metro_tunnel.glb` | **Metro Tunnel** — new board `/motion-lab/metro-tunnel-stage.html` |
| `old_metro_tunnel_free.glb` | Preferred free variant (copy from cleanup if missing) |

Nick source free mesh:
`~/DUPLICATES_SAFE_TO_DELETE/glb_cleanup_20260717/princessdownloads_slow n steady_GLB 3D THE PAGE/old_metro_tunnel_free.glb`

Copy onto product:

```bash
cp ~/DUPLICATES_SAFE_TO_DELETE/glb_cleanup_20260717/princessdownloads_slow\ n\ steady_GLB\ 3D\ THE\ PAGE/old_metro_tunnel_free.glb \
  ~/percfectstudios/assets_3d/stages/old_metro_tunnel_free.glb
cp ~/percfectstudios/assets_3d/stages/old_metro_tunnel_free.glb \
  ~/percfectstudios/static/motion-lab/old_metro_tunnel_free.glb
```

Served as `/motion-lab/old_metro_tunnel.glb` (and `_free`) via allowlist + `assets_3d/stages` search in `app.py`.
