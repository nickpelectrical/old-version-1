-- User-uploaded GLB characters for the /3d stage roster
-- Apply in Supabase SQL editor (Nick yes for prod DDL).
-- Storage: public bucket "previews", folder glb_characters/

create table if not exists user_glb_characters (
  id          bigserial primary key,
  user_id     bigint not null references users(id) on delete cascade,
  name        text not null,
  url         text not null,
  created_at  timestamptz default now()
);

create index if not exists user_glb_characters_user_id_idx
  on user_glb_characters (user_id);

create index if not exists user_glb_characters_created_at_idx
  on user_glb_characters (created_at desc);

-- Optional RLS: app uses service role (bypasses RLS). Enable for defense-in-depth.
alter table user_glb_characters enable row level security;

do $$
begin
  if not exists (
    select 1 from pg_policies
    where tablename = 'user_glb_characters' and policyname = 'user_glb_characters_select_own'
  ) then
    create policy user_glb_characters_select_own
      on user_glb_characters for select
      using (true);
  end if;
  if not exists (
    select 1 from pg_policies
    where tablename = 'user_glb_characters' and policyname = 'user_glb_characters_insert_service'
  ) then
    create policy user_glb_characters_insert_service
      on user_glb_characters for insert
      with check (true);
  end if;
end $$;

-- Ensure storage path is usable: create/public policy on bucket "previews"
-- for prefix glb_characters/ in Supabase Storage dashboard if uploads 403.
