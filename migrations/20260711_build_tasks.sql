-- Optional Grok Build bridge queue (run in Supabase SQL editor if you want cloud persistence).
-- App also falls back to local data/build_tasks.json when this table is missing.

create table if not exists build_tasks (
  id            bigserial primary key,
  title         text,
  prompt        text not null,
  status        text not null default 'pending',
  -- pending | approved | running | done | failed | cancelled
  result        text,
  created_by    bigint references users(id) on delete set null,
  created_at    timestamptz default now(),
  updated_at    timestamptz default now(),
  claimed_at    timestamptz,
  completed_at  timestamptz
);

create index if not exists build_tasks_status_idx on build_tasks (status, id);
