-- PERCFECTSTART welcome promo — bonus wallet credits
-- Run in Supabase SQL editor (or apply via your migration process).
-- 1 credit = 1 image · ~3–6 credits ≈ 1s video

INSERT INTO promo_codes (code, description, image_credits, video_credits, max_uses, max_uses_per_user, active)
VALUES (
  'PERCFECTSTART',
  'Percfect Start — 50 wallet credits welcome bonus',
  50,
  0,
  NULL,          -- unlimited total uses
  1,             -- one redeem per user
  true
)
ON CONFLICT (code) DO UPDATE SET
  description       = EXCLUDED.description,
  image_credits     = EXCLUDED.image_credits,
  video_credits     = EXCLUDED.video_credits,
  max_uses_per_user = EXCLUDED.max_uses_per_user,
  active            = EXCLUDED.active;
