-- Battle economy (handoff sept 18, Parts 3-5). Code already reads users.tickets /
-- tickets_daily_at / card_deck; they were missing, so every non-admin battle failed.
alter table users add column if not exists tickets int default 0;
alter table users add column if not exists tickets_daily_at date;
alter table users add column if not exists card_deck jsonb default '[]'::jsonb;
alter table users add column if not exists battle_seconds int default 0;  -- Rewards playtime ladder

-- Net ticket flow per player from day one (handoff 4.7).
create table if not exists ticket_ledger (
  id bigint generated always as identity primary key,
  user_id bigint not null,
  delta int not null,
  reason text not null,
  created_at timestamptz not null default now()
);
create index if not exists ticket_ledger_user_idx on ticket_ledger (user_id, created_at desc);
notify pgrst, 'reload schema';
