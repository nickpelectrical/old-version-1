-- Video chain grouping (extend / trim / re-roll / last-frame continuations).
-- Safe to run multiple times. App also stores chain:<id> in source_page as fallback.

alter table if exists public.generations
  add column if not exists chain_id text;

create index if not exists generations_user_chain_id_idx
  on public.generations (user_id, chain_id);

-- Backfill from source_page markers written before this column existed.
update public.generations
set chain_id = substring(source_page from 7)
where chain_id is null
  and source_page like 'chain:%'
  and length(source_page) > 6;
