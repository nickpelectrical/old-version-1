ALTER TABLE characters
  ADD COLUMN IF NOT EXISTS motion_profile jsonb NOT NULL DEFAULT '{}'::jsonb;