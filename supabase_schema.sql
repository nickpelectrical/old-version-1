-- Run this in your Supabase SQL editor

create table if not exists users (
  id               bigserial primary key,
  username         text unique not null,
  password         text not null,
  email            text,
  birthday         text,
  is_adult         boolean default false,
  signup_ip        text,
  is_admin         boolean default false,
  api_key1         text unique,
  api_key2         text unique,
  images_today     int default 0,
  videos_today     int default 0,
  last_reset       timestamptz default now(),
  picture_credits  int default 0,
  video_credits    int default 0,
  created_at       timestamptz default now()
);

-- Run these if upgrading an existing database:
alter table users add column if not exists email text;
alter table users add column if not exists display_name text;
alter table users add column if not exists is_adult boolean default false;
alter table users add column if not exists signup_ip text;
alter table users add column if not exists is_admin boolean default false;
alter table users add column if not exists stripe_customer_id text;
alter table users add column if not exists social_twitter text;
alter table users add column if not exists social_instagram text;
alter table users add column if not exists social_tiktok text;
alter table users add column if not exists social_youtube text;
alter table users add column if not exists social_website text;
update users set is_adult = true where birthday is not null and birthday <> '' and birthday::date <= (current_date - interval '18 years');

-- Allow guest princess generations in history (optional)
alter table generations alter column user_id drop not null;

create table if not exists generations (
  id          bigserial primary key,
  user_id     bigint references users(id) on delete cascade,
  type        text check (type in ('image','video')),
  prompt      text,
  output_url  text,
  created_at  timestamptz default now()
);

-- Promo / offer codes (free credits or limited-use campaigns)
create table if not exists promo_codes (
  id                 bigserial primary key,
  code               text unique not null,
  description        text,
  image_credits      int default 0,
  video_credits      int default 0,
  max_uses           int,
  uses_count         int default 0,
  max_uses_per_user  int default 1,
  expires_at         timestamptz,
  active             boolean default true,
  created_at         timestamptz default now()
);

create table if not exists promo_redemptions (
  id            bigserial primary key,
  user_id       bigint references users(id) on delete cascade,
  promo_code_id bigint references promo_codes(id) on delete cascade,
  redeemed_at   timestamptz default now(),
  unique(user_id, promo_code_id)
);

-- Private promo ladder (never list codes on public UI).
-- image_credits = unified wallet credits (1 credit = 1 image · ~6 credits = 1s video).
-- Ladder: Launch 25 · Sultan 50 · DA VIP 75 (= Try pack) · Motion 60 (~10s video).
insert into promo_codes (code, description, image_credits, video_credits, max_uses, max_uses_per_user, active)
values
  ('LAUNCH', 'Launch welcome — 25 wallet credits', 25, 0, null, 1, true),
  ('SULTANSPECIAL', 'Sultan VIP — 50 wallet credits', 50, 0, null, 1, true),
  ('DEVIANTVIP', 'DeviantArt VIP — 75 wallet credits (full Try pack)', 75, 0, null, 1, true),
  ('MOTIONLAUNCH', 'Motion launch — 60 wallet credits (~10s video or 60 images)', 60, 0, null, 1, true)
on conflict (code) do update set
  description = excluded.description,
  image_credits = excluded.image_credits,
  video_credits = excluded.video_credits,
  max_uses_per_user = excluded.max_uses_per_user,
  active = excluded.active;

-- Distributed generation queue (see migrations/20260710_generation_jobs.sql)
-- create table generation_jobs (...); claim_studio_job(); studio_queue_ahead();

-- Storage bucket for user uploads (optional, since xAI returns URLs directly)
-- Create a public bucket named "generations" in Supabase Storage dashboard
-- if you want to mirror/cache generated files.

-- User-uploaded GLB characters for /3d stage (see migrations/20260715_user_glb_characters.sql)
create table if not exists user_glb_characters (
  id          bigserial primary key,
  user_id     bigint not null references users(id) on delete cascade,
  name        text not null,
  url         text not null,
  created_at  timestamptz default now()
);

create index if not exists user_glb_characters_user_id_idx
  on user_glb_characters (user_id);
