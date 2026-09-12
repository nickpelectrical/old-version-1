-- Additive only. Right-click / scrape ingest from the Chrome extension.
-- Run in Supabase SQL editor after 001_post_history.sql and 002_ai_provider_keys.sql.

alter table if exists public.generations
  add column if not exists source_page text;

-- Public read on generations bucket objects is already required for thumbs.
-- If the bucket does not exist yet, create it in Storage UI as public `generations`.
