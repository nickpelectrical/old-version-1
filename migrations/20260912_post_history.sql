-- Percfect Posts: posted-history table
-- Run this once against Supabase (SQL editor or migration runner).
-- One row per (file, network) — updated in place on repost.

create table if not exists post_history (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references users(id) on delete cascade,
    file_id text not null,            -- id from /api/my-library (character/photo/video/background)
    file_kind text not null,          -- 'character' | 'photo' | 'video' | 'background'
    network text not null,            -- 'x' | 'instagram' | 'deviantart' | 'custom:<name>' etc.
    status text not null default 'posted',   -- 'posted' | 'scheduled' | 'failed'
    method text not null default 'manual',   -- 'api' | 'manual' | 'extension'
    url text,                         -- link to the live post, if known
    posted_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, file_id, network)
);

create index if not exists post_history_user_file_idx
    on post_history (user_id, file_id);

-- Row Level Security: users only ever see/write their own rows.
alter table post_history enable row level security;

drop policy if exists post_history_owner on post_history;
create policy post_history_owner on post_history
    for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);
