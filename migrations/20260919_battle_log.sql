-- Battle Cards fight log (Build Spec 2026-09-19, section 7): raw dice + stat inputs beside the agent's
-- output on every battle, so any disputed result can be checked against the real numbers.
create table if not exists battle_log (
  id bigint generated always as identity primary key,
  user_id bigint not null,
  mode text not null,
  duration int not null,
  fighters jsonb,
  dice jsonb,
  ruling jsonb,
  agent jsonb,
  winner_side int,
  money jsonb,
  created_at timestamptz not null default now()
);
create index if not exists battle_log_user_idx on battle_log (user_id, created_at desc);
notify pgrst, 'reload schema';
