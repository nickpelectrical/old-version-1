-- Percfect API v1: keys + jobs. Run once in the Supabase SQL editor.
-- We never store the raw key, only a SHA-256 hash plus a short prefix for display.
-- users.id is bigserial, so user_id is bigint here.

create table if not exists api_keys (
  id            uuid primary key default gen_random_uuid(),
  user_id       bigint not null references users(id) on delete cascade,
  name          text default 'default',
  key_prefix    text not null,              -- e.g. "pk_live_a1b2c3" (safe to show)
  key_hash      text not null unique,       -- sha256 of the full key
  created_at    timestamptz default now(),
  last_used_at  timestamptz,
  revoked_at    timestamptz
);

create index if not exists api_keys_user_idx on api_keys(user_id);

-- Jobs started through the API. One API job = the site's two existing jobs
-- (character_one front shot → character_pack 360 + angles), tracked by stage.
create table if not exists api_jobs (
  id              uuid primary key default gen_random_uuid(),
  user_id         bigint not null references users(id) on delete cascade,
  api_key_id      uuid references api_keys(id),
  status          text not null default 'queued',   -- queued | running | success | failed
  stage           text not null default 'front',    -- front | pack_starting | pack | angles | done
  include_360     boolean default false,
  internal_job_id text,                             -- generation_jobs id of the current stage
  front_url       text,
  front_charged   int default 0,                    -- refunded if the pack step fails
  outputs         jsonb,                            -- {"front","left","back","right","spin_360"} urls
  error           text,
  credits_charged int default 0,                    -- estimate shown to the client
  created_at      timestamptz default now(),
  updated_at      timestamptz default now()
);

create index if not exists api_jobs_user_idx on api_jobs(user_id);
