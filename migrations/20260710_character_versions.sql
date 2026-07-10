-- Outfit / accessory looks as versions on the same character (not new roster rows).
ALTER TABLE characters
  ADD COLUMN IF NOT EXISTS versions jsonb DEFAULT '[]'::jsonb;

ALTER TABLE characters
  ADD COLUMN IF NOT EXISTS active_version_id text DEFAULT 'v1';
