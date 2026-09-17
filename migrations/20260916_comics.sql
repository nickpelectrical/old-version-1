-- Percfect Comics — comic book generator (percfectai.com/comics)
-- Run in the Supabase SQL editor.

create table if not exists comics (
  id             uuid primary key default gen_random_uuid(),
  user_id        bigint not null references users(id) on delete cascade,
  title          text,
  style          text not null,
  plot           text,
  start_beat     text,
  end_beat       text,
  page_count     int not null default 6,
  character_ids  jsonb not null default '[]',
  -- 'stacked' = one call per page, 'separate' = one call per character then composite
  render_mode    text not null default 'stacked',
  status         text not null default 'pending'
                 check (status in ('pending','processing','done','failed')),
  beats          jsonb not null default '[]',   -- one planned beat per page
  sheets         jsonb not null default '[]',   -- [{character_id, name, sheet_url}]
  pages          jsonb not null default '[]',   -- [{n, url, beat}]
  error          text,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now()
);

create index if not exists idx_comics_user on comics (user_id, created_at desc);

-- The job queue's kind whitelist predates several studio task kinds; refresh it so
-- comic builds (and the other kinds added since) can be queued on the postgres backend.
alter table generation_jobs drop constraint if exists generation_jobs_kind_check;
alter table generation_jobs add constraint generation_jobs_kind_check check (kind in (
  'image','batch','video','extend','arena','spin','fight',
  'api_video','api_image','character_one','character_finalize',
  'character_refine','character_restyle','character_adjust',
  'character_pack','character_precision_seed','character_split_version',
  'motion_build_character_preview','motion_build_character',
  'motion_save_background','motion_retarget',
  'princess_image','picture_logo','trading_card','comic_build'
));
