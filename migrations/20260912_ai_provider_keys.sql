-- Percfect Posts: AI chat provider keys (Grok / Gemini / Claude / OpenAI)
-- Used for description + tags generation only — NOT for image/video gen,
-- which stays on the existing xAI Imagine path. Run once in Supabase.

create table if not exists ai_provider_keys (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references users(id) on delete cascade,
    provider text not null,             -- 'grok' | 'gemini' | 'claude' | 'openai'
    enabled boolean not null default false,
    key_encrypted text,                 -- Fernet-encrypted user-pasted key; null if use_platform_key
    use_platform_key boolean not null default false,  -- Grok "Connect" = bill to platform key
    last_tested_at timestamptz,
    last_test_ok boolean,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, provider)
);

alter table ai_provider_keys enable row level security;

drop policy if exists ai_provider_keys_owner on ai_provider_keys;
create policy ai_provider_keys_owner on ai_provider_keys
    for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- Extension pairing: reuses the EXISTING users.api_key1 / api_key2 columns
-- and the require_api_key decorator already in app.py (Kodi uses the same
-- mechanism today). No new table needed for extension auth.
