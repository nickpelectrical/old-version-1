# Pages CHANGELOG

## 2026-07-15 — /3d user GLB character roster (task 867c7816)

### What
- Upload + select **your own** Meshy GLB characters on `/3d` (login required for upload).
- Default Meshy6 remains always available.
- Selection reloads the stage iframe with `?glb=<public url>` for **both** Stage board and Colosseum (and fullscreen link).
- Does **not** modify `prototypes/stage-board.html` or `colosseum-stage.html`.

### Files
- `api_3d_characters.py` — `GET /api/3d/my-characters`, `POST /api/3d/upload-character`
- `templates/percfect_3d.html` — roster dropdown + upload control
- `migrations/20260715_user_glb_characters.sql` — table DDL
- `supabase_schema.sql` — table documented

### app.py wire (required — 2 lines near other route imports)
```python
from api_3d_characters import register_3d_character_routes
register_3d_character_routes(app)
```

### PR description — SQL migration
```sql
-- migrations/20260715_user_glb_characters.sql
create table if not exists user_glb_characters (
  id          bigserial primary key,
  user_id     bigint not null references users(id) on delete cascade,
  name        text not null,
  url         text not null,
  created_at  timestamptz default now()
);
create index if not exists user_glb_characters_user_id_idx on user_glb_characters (user_id);
```
Storage: bucket **`previews`**, path `glb_characters/{user_id}/{uuid}_{name}.glb`, content-type `model/gltf-binary`. Max ~40MB.

### Deploy-sensitive
- Needs Supabase env (`SUPABASE_URL` + service key) already on Render.
- Apply migration in Supabase SQL editor before relying on upload in prod.
- Confirm bucket `previews` allows public read for `glb_characters/**` (stage loads by public URL).

### Verify
1. Logged out: `/3d` shows Meshy6 only; upload returns login error.
2. Logged in: upload a small `.glb` → appears in dropdown → iframe reloads with Supabase URL.
3. Switch Stage board ↔ Colosseum → same selected `?glb=` preserved.
4. Full screen link uses same GLB.
