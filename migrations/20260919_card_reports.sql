-- "Report a problem" on the Card Studio six-pose sheet (kept across deploys, unlike data/*.json on Render).
create table if not exists card_reports (
  id bigint generated always as identity primary key,
  user_id bigint not null,
  sheet_url text not null,
  note text,
  status text not null default 'open',
  created_at timestamptz not null default now()
);
create index if not exists card_reports_status_idx on card_reports (status, created_at desc);
notify pgrst, 'reload schema';
