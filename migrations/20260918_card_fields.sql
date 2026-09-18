-- Card fields on characters (2026-09-18). Code already reads and writes these:
-- Card Studio save, the Library "Cards" section, Battle Cards XP/levels.
-- Additive only: no existing data changes.
alter table characters add column if not exists card_art_url text;
alter table characters add column if not exists card_serial text;
alter table characters add column if not exists card_tagline text;
alter table characters add column if not exists card_rarity text default 'R';
alter table characters add column if not exists card_theme text default 'H';
alter table characters add column if not exists card_number int default 0;
alter table characters add column if not exists card_stats jsonb;
alter table characters add column if not exists card_abilities jsonb;
alter table characters add column if not exists card_level int default 1;
alter table characters add column if not exists card_xp int default 0;
alter table characters add column if not exists card_plate jsonb;
notify pgrst, 'reload schema';
