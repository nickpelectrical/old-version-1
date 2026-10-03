-- Email verification + opt-in marketing list (run in Supabase SQL editor).
alter table users add column if not exists email_verified boolean not null default false;
alter table users add column if not exists email_verified_at timestamptz;
alter table users add column if not exists marketing_opt_in boolean not null default false;
alter table users add column if not exists marketing_opt_in_at timestamptz;
create index if not exists users_marketing_opt_in_idx on users (marketing_opt_in) where marketing_opt_in;
