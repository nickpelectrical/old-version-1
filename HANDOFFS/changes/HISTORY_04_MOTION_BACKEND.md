# CHANGE HISTORY — 04_MOTION_BACKEND

**Auto-built from git** · 393 commits

Regenerate: `python3 scripts/build_handoff_history.py`

New agent work → `sessions/YYYY-MM-DD_AGENTNAME_LANE.md` (see README.md).

---

**2026-07-13 · nickpelectrical · Restore Jul 10 character prompts + facing forward. ·** `app.py`, `studio_task_handlers.py`

**2026-07-13 · nickpelectrical · Fix Percfect Precision: first search result + 1:1 xAI framing. ·** `app.py`, `studio_task_handlers.py`

**2026-07-13 · nickpelectrical · Prompt guard: no one touches prompts without Nick's password. ·** `app.py`

**2026-07-13 · nickpelectrical · Prompt guard: Nick edits prompts and crop code himself — agents never. ·** `app.py`

**2026-07-13 · nickpelectrical · Prompt guard: no password exists — agents never edit prompts or crop code. ·** `app.py`

**2026-07-13 · nickpelectrical · Prompt guard: need Nick password to edit prompts or crop code. ·** `app.py`

**2026-07-13 · nickpelectrical · Admin banner: NO ONE TOUCHES MY PROMPTS EVER + code guard comment. ·** `app.py`

**2026-07-13 · nickpelectrical · Revert crop/aspect prompt guard change — do not touch without owner approval. ·** `app.py`

**2026-07-13 · nickpelectrical · Characters 1:1: API + letterbox only — stop injecting ratio into prompt. ·** `app.py`

**2026-07-13 · nickpelectrical · Jul 10 character prompt + facing forward on Start building. ·** `app.py`

**2026-07-12 · nickpelectrical · Precision: prompt box is Google-only; xAI never receives it. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision: prompt box for Google only; gen is photo-only character prompt. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision: a portrait of {prompt}; first search hit is the ref. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision web search: restore a portrait of "{prompt}". ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Percfect Precision: fetch seed → show in ref slot → auto-generate. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Restore Percfect Precision search: picture of {prompt}. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters pack: L/R/back reference is the approved front only. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters page: say Outfit, not Version. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Clarify refine is optional fix only — front facing is automatic. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: front view facing forward; clarify edit/version wording. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: one reference photo only. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: square without stretch — no forced API aspect on refs. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: lock all gens to 1:1 only (force_aspect). ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Stop mutating/stretching reference photos on upload and Characters. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Photos default size Auto: xAI auto for text, omit aspect on ref edits. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Fix Photos single gen, batch ×5/×10, and reference slot → prompt mapping. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Speed up all xAI gens: fail-fast image, multi-key, adaptive video poll (GO). ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Ship PERCFECT CHARACTERS board: Start building, Precision, pack 40. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Fix Photos: show finished results and restore page gallery. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Threedom: GTA trading cards with official P-crown logo. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Harden photo generation: rehost refs, explicit image keys, edit fallbacks. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Batch of 10: parallel across all xAI keys with explicit per-request keys. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Round-robin all xAI keys for photo gen — stop pinning every job to key #0. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Faster photo batch of 10 via single multi-image API call; add size chips. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Ship mock-based live pages: Photos (size option), Videos, Characters, Hub, Home. ·** `app.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Ship job-poll hang fix + D-box P0 ops pack. ·** `app.py`

**2026-07-12 · nickpelectrical · Image gen: real fail-fast — no stacked timeouts past 1 minute. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena two-male slap line: outraged delivery + shocked other party. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: male+male intimate chips resolve to slap, not heat. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena Hug: male+male uses the slap line, not heated hug. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena High Five: male+male is only a plain high five. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena High Five heated: M+F or F+F only, never male+male. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena High Five: heated prompt only for male+female pairs. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: update High Five action prompt text. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: fix High Five spelling affait → affair. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: High Five exact original action string. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: restore High Five action text as before. ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: accurate interactions + matching backgrounds; fix hug typos. ·** `app.py`

**2026-07-12 · nickpelectrical · Align support product facts with Characters Precision + outfit rules. ·** `app.py`

**2026-07-12 · nickpelectrical · Remove CRITICAL wording from character pose prompts. ·** `app.py`

**2026-07-12 · nickpelectrical · Characters pack angles: plain left / right / about-face prompts. ·** `app.py`

**2026-07-12 · nickpelectrical · Fix ref photo stretch look: contain preview; preserve AR on upload. ·** `app.py`

**2026-07-12 · nickpelectrical · Stop stretching referenced Photos: never force aspect_ratio on edits. ·** `app.py`

**2026-07-12 · nickpelectrical · Photos size: default Auto chip; click again or re-click ratio to return. ·** `app.py`

**2026-07-12 · nickpelectrical · Photos: empty prompt + any ratio allowed; auto remake is resize/upscale 8k. ·** `app.py`

**2026-07-12 · nickpelectrical · Photos: allow empty prompt when a style chip is selected. ·** `app.py`

**2026-07-12 · nickpelectrical · Photos: empty prompt + refs auto-fill remake line for size (no stretch). ·** `app.py`

**2026-07-12 · nickpelectrical · Studios page: rename Hub → Studios and fix card artwork. ·** `app.py`

**2026-07-12 · nickpelectrical · Ship Photos three-column board with split 4/6/8 and batch 5/10. ·** `app.py`

**2026-07-12 · nickpelectrical · Fix Arena 500 and launch full-page Colosseum stage. ·** `app.py`

**2026-07-12 · nickpelectrical · Add full-page Arena stage prototype at /proto/arena. ·** `app.py`

**2026-07-12 · nickpelectrical · Fix buy-credits Stripe: public return URLs, promo ladder, sub metadata. ·** `app.py`

**2026-07-12 · nickpelectrical · Make promo codes a coherent private wallet ladder. ·** `app.py`

**2026-07-12 · nickpelectrical · Fix Stripe checkout to charge UI pack amounts; unstick princess from Stripe. ·** `app.py`

**2026-07-12 · nickpelectrical · Add all-princesses picker prototype at /proto/princesses. ·** `app.py`

**2026-07-12 · nickpelectrical · Alias /studios/photos|videos and bust studio_jobs cache. ·** `app.py`

**2026-07-12 · nickpelectrical · Bind each person to their own API key only — no cross-person fallthrough. ·** `app.py`

**2026-07-12 · nickpelectrical · Hard-separate chat, voice, and image API keys — no mixing. ·** `app.py`

**2026-07-12 · nickpelectrical · Each speech agent uses only its own API key — no borrow, no image pool. ·** `app.py`

**2026-07-12 · nickpelectrical · Keep speech on dedicated keys; only image/video shuffle XAI_API_KEYS. ·** `app.py`

**2026-07-12 · nickpelectrical · Rotate API keys for Vanessa chat, TTS, and image gen across the full pool. ·** `app.py`

**2026-07-12 · nickpelectrical · Speed up photo generation: fast model first, fail-fast on errors. ·** `app.py`

**2026-07-12 · nickpelectrical · Backend maps ref emojis to <IMAGE_N> for photo generate and batch. ·** `app.py`

**2026-07-12 · nickpelectrical · Image/video generate: prefer all-models keys and try model id fallbacks. ·** `app.py`

**2026-07-12 · nickpelectrical · Prefer all-models API key and wider model fallbacks for Vanessa/Sal. ·** `app.py`

**2026-07-12 · nickpelectrical · Vanessa speaks with Grok Ara voice; fix Mira Talk mic. ·** `app.py`

**2026-07-12 · nickpelectrical · Ship Vanessa as speech personal assistant (Talk + Speak + portrait). ·** `app.py`

**2026-07-12 · nickpelectrical · Fix Sal (grok-4.3 path) and log agent issues to GROK_AGENT_REPORTS.md for Grok Build. ·** `app.py`

**2026-07-12 · nickpelectrical · Hide Vanessa/Mira from non-admins: 404 API and no public homepage mount. ·** `app.py`

**2026-07-12 · nickpelectrical · Expose is_admin on session-info for homepage Vanessa bootstrap. ·** `app.py`

**2026-07-12 · nickpelectrical · Admin companions: Vanessa Fast/Smart switch + Mira; Ashley/Sal stay on Support. ·** `app.py`

**2026-07-12 · nickpelectrical · Make Vanessa use the same working xAI path as Ashley. ·** `app.py`

**2026-07-12 · nickpelectrical · Fix Vanessa chat failures and mic speech-to-text reliability. ·** `app.py`

**2026-07-12 · nickpelectrical · Ship Vanessa admin popup: snapshot, speech-to-text, Sal site brain. ·** `app.py`

**2026-07-12 · nickpelectrical · Ship Ashley→Sal escalation inbox so Sal remembers bug handoffs. ·** `app.py`

**2026-07-12 · nickpelectrical · Add legal footer: About, Terms, Privacy, Disclaimer ·** `app.py`

**2026-07-12 · nickpelectrical · Account age matches Grok/xAI (13+), not site 18+ product rule ·** `app.py`

**2026-07-12 · nickpelectrical · Scrub adult/18+ product framing; DOB age only; moderated content ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: no adult/18+ badges — Lewd chip only, Stripe-safe UI ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: Stripe-safe labels — no adult/lewd marketing copy ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: remove adult labels — 18+ on options only ·** `app.py`

**2026-07-12 · nickpelectrical · Arena 18+ surcharge is +15 credits (not 12/20) ·** `app.py`

**2026-07-12 · nickpelectrical · Arena 18+: one surcharge for catalog and Lewd ·** `app.py`

**2026-07-12 · nickpelectrical · Arena: live stage, 18+ catalog pricing, instant location BG ·** `app.py`

**2026-07-12 · nickpelectrical · Restart design: Colosseum Arena, multi-hue pages, keep all chips ·** `app.py`

**2026-07-11 · nickpelectrical · Report analyzer 2.8.1 features on /health for launch checks ·** `motion_analyzer`

**2026-07-11 · nickpelectrical · Launch Motion overlay v2: multi-color stage + master skeletal retarget ·** `app.py`, `motion_analyzer`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Ship Photos 3-ref + Video single start frame ·** `app.py`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Drop prop tier: Version change is always full look at 10 credits ·** `app.py`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Fix Version 2 restyle: flatten job results so UI sees character ·** `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Version rules: prop 5 same card, outfit Version 2 same card, split +360 for 30 ·** `app.py`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Character multi-ref photos: 2 credits each, @Image N prompts, max 7 ·** `app.py`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Grok Build bridge: Copy button, task queue, local worker ·** `app.py`

**2026-07-11 · nickpelectrical · Admin Support: grok multi-agent architect (admin-only) ·** `app.py`

**2026-07-11 · nickpelectrical · Support: hide Debug Team UI and API from non-admins ·** `app.py`

**2026-07-11 · nickpelectrical · Promo: plain “doesn’t exist” / “is expired” messages only ·** `app.py`

**2026-07-11 · nickpelectrical · Promo wrong code: clear message, stay on Offers page ·** `app.py`

**2026-07-11 · nickpelectrical · Fix promo redeem: no 500, accept launchmotion alias, re-open LAUNCH ·** `app.py`

**2026-07-11 · nickpelectrical · Fix Support page on percfectai.com (Vercel edge 404) ·** `app.py`

**2026-07-11 · nickpelectrical · Launch studios hub: black mockup tiles, Motion + Character Shop, coupons ·** `app.py`

**2026-07-11 · nickpelectrical · xAI multi-ref: paste photo into prompt inserts <IMAGE_N> tags ·** `app.py`

**2026-07-11 · nickpelectrical · Unlist all premade shop characters (Tyrion) via local force catalog ·** `app.py`

**2026-07-10 · nickpelectrical · Motion v2.6: keep full clip duration (6–10s+), primary isolation ·** `app.py`, `motion_analyzer`

**2026-07-10 · nickpelectrical · Fix dual skeletal overlay: real 2-body tracks + both skeletons on stage ·** `app.py`, `motion_analyzer`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: harden 2-character track + dual UI detection ·** `app.py`, `motion_analyzer`

**2026-07-10 · nickpelectrical · Think smarter: search a portrait of "prompt"; quiet UI ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Unified credits; fix rename; Version 2 look tiers (5/10) ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix character gen wallet + Motion file picker ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Tune Super accuracy for real/named characters blocked on text ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Add Super accuracy character redo (5 credits, web picture seed) ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix character Version 2: store looks without missing DB columns ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Outfit/accessories as character versions (v1/v2), 4 credits, not new roster ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion character: preview first photo (1 credit) before 50-credit pack ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Harden skeletal overlay end-to-end ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix skeletal overlay failing immediately: durable extract assets ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion background: 3 timed refs for photo fill (start/mid/end) ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion character: 3 timed refs, face-first (never lead with faceless end) ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion character seed: sharper identity for Character generate-one ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion extract pack: call Character page handlers only ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion backgrounds: photo fill-in-the-blanks → library + Arena ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Revert custom character prompt rewrites; use Character page prompts only ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion pack: square white-card prompt + 1:1 dimensions ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion extract build: full 50-credit character pack ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion: real skeletal overlay — analyze character shot + map to motion track ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: build character from extract + fill BG still for Arena ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: fix empty layover — always paint character on plate ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Arena: restore Other interactions + Lewd random as chips ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: async track, extract/stage map, skeletal layover ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Central studio task handler registry for all generation types ·** `app.py`, `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix Motion: non-blocking wake + reliable video pick/upload ·** `app.py`

**2026-07-10 · nickpelectrical · Split agents: customer chat vs backend bug debug ·** `app.py`

**2026-07-10 · nickpelectrical · User support escalates clear bugs to debug agent ·** `app.py`

**2026-07-10 · nickpelectrical · Dual support agents: debug team + front user help ·** `app.py`

**2026-07-10 · nickpelectrical · Rewrite Debug Team Support instructions cleanly ·** `app.py`

**2026-07-10 · nickpelectrical · Fix unterminated string in support instructions ·** `app.py`

**2026-07-10 · nickpelectrical · Fix Debug Team Support instructions string syntax ·** `app.py`

**2026-07-10 · nickpelectrical · Brand Support as Debug Team Support ·** `app.py`

**2026-07-10 · nickpelectrical · Support agent: full Responses curl (grok-4.3 + tools) ·** `app.py`

**2026-07-10 · nickpelectrical · Support agent: xAI /v1/responses with grok-4.3 ·** `app.py`

**2026-07-10 · nickpelectrical · Add Support page with Grok agent chat hook ·** `app.py`

**2026-07-10 · nickpelectrical · Fix Motion upload: bypass Vercel body limit, add CORS for direct Render POST ·** `app.py`

**2026-07-10 · nickpelectrical · Fix Motion extract reliability and skeleton preview ·** `app.py`

**2026-07-10 · nickpelectrical · Fix rename save: supabase update has no .select() ·** `app.py`

**2026-07-10 · nickpelectrical · Arena: custom interaction option (user-written scene) ·** `app.py`

**2026-07-10 · nickpelectrical · Watermark premade shop previews until purchase ·** `app.py`

**2026-07-10 · nickpelectrical · Fix character rename; shop default 30 credits; admin-only list UX ·** `app.py`

**2026-07-10 · nickpelectrical · Fix library empty characters: harden /api/my-library per-row load ·** `app.py`

**2026-07-10 · nickpelectrical · Repair Characters page: remove poll hack, fix job client, restore pack vars ·** `app.py`

**2026-07-10 · nickpelectrical · Fix character gen "API key required" job poll fallback ·** `app.py`

**2026-07-10 · nickpelectrical · Route Character Shop buy/list under /studios for Vercel rewrites ·** `app.py`

**2026-07-10 · nickpelectrical · Add premade Character Shop (buy roster clones with credits) ·** `app.py`

**2026-07-10 · nickpelectrical · Restore video extend on PERCFECT ARENA after generate ·** `app.py`

**2026-07-10 · nickpelectrical · Character build: drop photo and add optional prompt together ·** `app.py`

**2026-07-10 · nickpelectrical · Fix Arena: load roster from library API + one fighter picker (2–3) ·** `app.py`

**2026-07-10 · nickpelectrical · Fix character side profiles: opposite left/right facing + pose order ·** `app.py`

**2026-07-10 · nickpelectrical · Fix character name save failing after profile edit ·** `app.py`

**2026-07-10 · nickpelectrical · Fix live 404s: serve Photos/Videos under /percfectstudios/* ·** `app.py`

**2026-07-10 · nickpelectrical · Split studios into dedicated pages: PERCFECT PHOTOS, PERCFECT VIDEOS, Characters, Arena, Motion ·** `app.py`

**2026-07-10 · nickpelectrical · Motion BG fill: recreate empty scene from refs, strip residual shadows ·** `app.py`

**2026-07-10 · nickpelectrical · Add user-only library sidebar across Studio, Arena, Motion ·** `app.py`

**2026-07-10 · nickpelectrical · Fix character roster blank: JSON auth + server-side preload ·** `app.py`

**2026-07-10 · nickpelectrical · Motion 4.5: fix started+error race — disk job store + cleaner poll UI ·** `app.py`

**2026-07-10 · nickpelectrical · Fix async job polling on character flows; expose 15-slot handler status ·** `app.py`

**2026-07-10 · nickpelectrical · Async all generation types through 5-slot queue ·** `app.py`

**2026-07-10 · nickpelectrical · Async generation jobs: 5 parallel slots + xAI key pool ·** `app.py`

**2026-07-10 · nickpelectrical · Restore unified credit_wallet after accidental revert ·** `app.py`

**2026-07-10 · nickpelectrical · Fix Studios extend JS load and animate-this default for image-to-video ·** `app.py`

**2026-07-10 · nickpelectrical · Use two Google demo API keys: iframe browse + Static snap ·** `app.py`

**2026-07-10 · nickpelectrical · Two Google keys: iframe browse vs server Street View Static snap ·** `app.py`

**2026-07-10 · nickpelectrical · Split iframe Maps key from keyless Playwright snap ·** `app.py`

**2026-07-10 · nickpelectrical · Use Google Maps JS for Arena picker; Playwright for snap only ·** `app.py`

**2026-07-10 · nickpelectrical · Use Playwright Docker image for reliable Street View capture on Render ·** `app.py`

**2026-07-10 · nickpelectrical · Fix Street View preview and Render Playwright capture ·** `app.py`

**2026-07-10 · nickpelectrical · Lock Globe Select to Street View only ·** `app.py`

**2026-07-10 · nickpelectrical · Arena Globe Select: Street View modal with Playwright capture ·** `app.py`

**2026-07-10 · nickpelectrical · Isolate Take it to the Streets; hide Globe Snap completely ·** `app.py`

**2026-07-10 · nickpelectrical · Take it to the Streets — free OSM map snap; hide Globe Snap ·** `app.py`

**2026-07-09 · nickpelectrical · Globe Snap page, Motion/Arena split, dev banners ·** `app.py`

**2026-07-09 · nickpelectrical · Restore xAI 360° spin for character pack (50 credits) ·** `app.py`

**2026-07-09 · nickpelectrical · Restore character pack 360° spin on live site ·** `app.py`

**2026-07-09 · nickpelectrical · Disable live 360° character spin; fix pack pricing display ·** `app.py`

**2026-07-09 · nickpelectrical · Video costs 6 credits per second; images stay 1 credit ·** `app.py`

**2026-07-08 · nickpelectrical · Add local venv/conda test helpers for motion analyzer ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · v2.5.3: revert color refinement, restore stable motion pipeline ·** `app.py`, `motion_analyzer`

**2026-07-08 · nickpelectrical · v2.5.2: fix NumPy 2.x mask broadcast (H,W) vs (H,W,1) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · v2.5.1: fix mask shape broadcast (H,W,1) -> (H,W) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · v2.5.0: color-similarity mask expansion for static character regions ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · feat(motion): v2.4.0 coordinate recheck pass + sample every 2nd frame ·** `app.py`, `motion_analyzer`

**2026-07-08 · nickpelectrical · chore(render): standard plan ($25) for main app + motion analyzer ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · chore(render): set starter plan for main app + motion analyzer ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · chore(motion): remove Vast Jupyter test files ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): Vast CPU retest — git clone setup, vast_pull.sh ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · add motion_analyzer Jupyter retest notebook for Vast.ai ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): v2.3.0 stream frames to disk, cap at 720p ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · refactor(motion): v2.2.3 per-request analyzer, unified landmarker, fix CORS ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): v2.2.2 use proven Docker base + CPU delegate + libgles2 ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): v2.2.2 CPU delegate + libgles2 for headless Docker ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): CPU-only Tasks API for headless Docker (v2.2.1) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): CPU-only MediaPipe Tasks API for headless Docker ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): add GLES libs for MediaPipe in Docker ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · fix(motion): migrate to MediaPipe Tasks API (no mp.solutions) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Docker python 3.11 for mediapipe==0.10.21 ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Add runtime.txt python-3.11.9 for mediapipe 0.10.21 wheels ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Restore mp.solutions analyzer for mediapipe 0.10.21 ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Downgrade mediapipe==0.10.21 (restore mp.solutions) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Pin mediapipe==0.10.21 (mp.solutions removed in 0.10.31+) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Add dual-character motion analysis (character_count 1|2) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Add motion_analyzer v2 service (POST /analyze-motion) ·** `motion_analyzer`

**2026-07-08 · nickpelectrical · Unified credit wallet with session passes and monthly subscriptions ·** `app.py`

**2026-07-08 · nickpelectrical · DIY 360° stage orbit spin from 4 ortho shots (no xAI video) ·** `app.py`

**2026-07-08 · nickpelectrical · Add Three.js 3D performance stage on Motion page ·** `app.py`

**2026-07-08 · nickpelectrical · BYO extend visible everywhere; async motion analysis polling ·** `app.py`

**2026-07-08 · nickpelectrical · Studios: saved library at bottom, video below image ·** `app.py`

**2026-07-08 · nickpelectrical · Extend BYO video like image uploads — data URI to xAI ·** `app.py`

**2026-07-08 · nickpelectrical · Studios extend UI + bring-your-own video extend ·** `app.py`

**2026-07-08 · nickpelectrical · Fix xAI video extend per official API docs ·** `app.py`

**2026-07-08 · nickpelectrical · Arena/motion extend: dedicated progress bar + default extend prompt ·** `app.py`

**2026-07-08 · nickpelectrical · Bump video timeouts to 20 min for 10–15s arena/motion clips ·** `app.py`

**2026-07-08 · nickpelectrical · Arena: exactly 2 characters, optional generate prompt, required extend ·** `app.py`

**2026-07-08 · nickpelectrical · xAI: lease idle keys; shuffle among free pool when busy ·** `app.py`

**2026-07-08 · nickpelectrical · xAI: round-robin shuffled key pool for concurrent jobs ·** `app.py`

**2026-07-08 · nickpelectrical · Arena: two-male smack prompt for all lustful actions ·** `app.py`

**2026-07-08 · nickpelectrical · Arena Lewd random: two-male pair uses fixed smack prompt ·** `app.py`

**2026-07-08 · nickpelectrical · Charge 50 credits when full profile lands on roster (360° complete) ·** `app.py`

**2026-07-08 · nickpelectrical · Open celebrate profile modal after character pack completes ·** `app.py`

**2026-07-08 · nickpelectrical · Character profile pack: fix PGRST204, 50 credits, inline Stripe pay ·** `app.py`

**2026-07-08 · nickpelectrical · Character pack: auto 360 after 4 ortho angles + zip download ·** `app.py`

**2026-07-08 · nickpelectrical · Fix approve/build 4 shots: skip motion_profile blocking character save ·** `app.py`

**2026-07-08 · nickpelectrical · Fix character finalize: persist front before 3 angle edits + retry ·** `app.py`

**2026-07-08 · nickpelectrical · Character generate: original prompt + facing forward; strip builder hints ·** `app.py`

**2026-07-08 · nickpelectrical · Tweak character front-shot prompts; back angle last in lineup order ·** `app.py`

**2026-07-08 · nickpelectrical · Arena: rename Brandon to Lewd random with +2 credit surcharge ·** `app.py`

**2026-07-08 · nickpelectrical · Arena: Other interactions dropdown at 1 credit/sec, no Brandon surcharge ·** `app.py`

**2026-07-08 · nickpelectrical · Brandon costs +2 video credits on top of clip length ·** `app.py`

**2026-07-08 · nickpelectrical · Add Invisible trampoline to Other interactions ·** `app.py`

**2026-07-08 · nickpelectrical · Add After the wine to Other interactions dropdown ·** `app.py`

**2026-07-08 · nickpelectrical · Arena: main interaction chips + Other interactions dropdown with Brandon ·** `app.py`

**2026-07-08 · nickpelectrical · Add coded lewd arena interactions with innocent chip labels ·** `app.py`

**2026-07-08 · nickpelectrical · Restore original Lust and hump-day action prompt text ·** `app.py`

**2026-07-08 · nickpelectrical · Rename High Five arena chip to Wednesday is hump day ·** `app.py`

**2026-07-08 · nickpelectrical · Label arena interaction Lust (was Lost/Hug) ·** `app.py`

**2026-07-08 · nickpelectrical · Fix arena action typos only: Lost label, spelling in prompts ·** `app.py`

**2026-07-08 · nickpelectrical · Revert Hug→Lost rename; fix spelling typos only in arena actions ·** `app.py`

**2026-07-08 · nickpelectrical · Shared character profile cards + arena extend + Lost action fix ·** `app.py`

**2026-07-08 · nickpelectrical · Character roster: clickable profile cards with shot picker and 360° view ·** `app.py`

**2026-07-08 · nickpelectrical · Add motion_profile skeletal coords on character finalize ·** `app.py`

**2026-07-08 · nickpelectrical · fix(motion): bypass Vercel timeout — call Render Flask directly ·** `app.py`

**2026-07-08 · nickpelectrical · restore: recover app.py from backup (fix empty file from tunnel test) ·** `app.py`

**2026-07-08 · nickpelectrical · test(motion): point Flask proxy at Vast GPU tunnel ·** `app.py`

**2026-07-08 · nickpelectrical · fix(motion): proxy analyze through Flask to fix browser network errors ·** `app.py`

**2026-07-08 · nickpelectrical · Expand Percfect Motion library: Combat/Sports/Dance/Racing + locations ·** `app.py`

**2026-07-07 · nickpelectrical · Add Percfect Motion v1 — cinematic scenes on the Arena engine ·** `app.py`

**2026-07-07 · nickpelectrical · Fix intermittent video timeouts: poll 5 min (was 3), server timeout 10 min ·** `app.py`

**2026-07-06 · nickpelectrical · Take down Princess + Pictures 2.0 (coming soon); drop Kodi/Princess from nav ·** `app.py`

**2026-07-06 · nickpelectrical · Add Percfect Protect sales landing page at /percfectprotect ·** `app.py`

**2026-07-06 · nickpelectrical · Persist generated videos to Supabase so they don't expire ·** `app.py`

**2026-07-06 · nickpelectrical · Picture Percfect studio: watermark + upscale + smart split all-in-one, AI logo generation, opacity/position/size options ·** `app.py`

**2026-07-05 · nickpelectrical · Rebalance credit packages + add native video extend ·** `app.py`

**2026-07-05 · nickpelectrical · job-next: zero storage writes on pickup — fixes RLS 500 ·** `app.py`

**2026-07-05 · nickpelectrical · bot job-next: tolerate claim marker RLS failure ·** `app.py`

**2026-07-05 · nickpelectrical · Remove duplicate _load_princess_job ·** `app.py`

**2026-07-05 · nickpelectrical · Fix queue 500: Supabase RLS blocks upsert — insert-only markers ·** `app.py`

**2026-07-05 · nickpelectrical · Queue backfill + bot tolerates 500 during deploy ·** `app.py`

**2026-07-05 · nickpelectrical · Fix princess queue index — bot job-next was 500 ·** `app.py`

**2026-07-05 · nickpelectrical · Princess: website queues jobs, Mac bot generates and uploads ·** `app.py`

**2026-07-05 · nickpelectrical · Princess generate: Pollinations fallback when Playwright fails on Render ·** `app.py`

**2026-07-05 · nickpelectrical · Reuse one browser per worker — stop launching Chromium on every image ·** `app.py`

**2026-07-05 · nickpelectrical · Fix Render generate: install Playwright Chromium at build ·** `app.py`

**2026-07-05 · nickpelectrical · Percper: select princess → Perchance generate → blurred previews on backend ·** `app.py`

**2026-07-05 · nickpelectrical · Build /percfectprincess: Perchance on page + capture paywall ·** `app.py`

**2026-07-05 · nickpelectrical · Add /percfectprincess as canonical princess generator URL ·** `app.py`

**2026-07-05 · nickpelectrical · Restore /percfectprincesses iframe page — /percper stays typing alias ·** `app.py`

**2026-07-05 · nickpelectrical · /percper is typing shortcut only — title from your Perchance export ·** `app.py`

**2026-07-05 · nickpelectrical · Use /percfectper URL — match perchance.org/percfectper slug ·** `app.py`

**2026-07-05 · nickpelectrical · Fix live /percper generation + capture on hosted engine ·** `app.py`

**2026-07-05 · nickpelectrical · Inline capture hooks in princess-engine (fix Vercel /static 404) ·** `app.py`

**2026-07-05 · nickpelectrical · Stronger capture: wrap generateImage, longer scans, cache bust ·** `app.py`

**2026-07-05 · nickpelectrical · Percper: browser studio iframe, no Pollinations/xAI ·** `app.py`

**2026-07-05 · nickpelectrical · Remove Perchance/xAI references from Percper UI ·** `app.py`

**2026-07-05 · nickpelectrical · New Percper page: own UI, 10 images per generate ·** `app.py`

**2026-07-05 · nickpelectrical · Revert princess_generate change — leave xAI code untouched ·** `app.py`

**2026-07-05 · nickpelectrical · Percper: Perchance only — no xAI footer, prompts, or generate endpoint ·** `app.py`

**2026-07-05 · nickpelectrical · Make /percper the canonical princess page URL ·** `app.py`

**2026-07-05 · nickpelectrical · Serve /percfectper and /percfectprincesses without redirect (Vercel proxy lag) ·** `app.py`

**2026-07-05 · nickpelectrical · Rename public princess page to /percfectper ·** `app.py`

**2026-07-05 · nickpelectrical · percfectprincesses: browser Perchance only (iframe), no server API ·** `app.py`

**2026-07-05 · nickpelectrical · percfectprincesses: Perchance API only (Mac bot backend), one image ~10s each ·** `app.py`

**2026-07-05 · nickpelectrical · Live /percfectprincesses: generate, host previews, unlock for users ·** `app.py`

**2026-07-03 · nickpelectrical · Permanent image storage: rehost xAI images to Supabase so they never expire ·** `app.py`

**2026-07-03 · nickpelectrical · Studio + copy tweaks: honest "free" copy, style highlight, None style, real downloads ·** `app.py`

**2026-07-01 · nickpelectrical · Fix blank page: iframe Perchance engine, paywall on parent, clean HTML tail ·** `app.py`

**2026-07-01 · nickpelectrical · Private page: real Perchance generator, site only captures/blurs/unlocks ·** `app.py`

**2026-07-01 · nickpelectrical · Princess: site backend only (xAI), zero Pollinations ·** `app.py`

**2026-07-01 · nickpelectrical · Private generator: 10 images, 70% blur previews, credit unlock ·** `app.py`

**2026-07-01 · nickpelectrical · Private page: serve Perchance generator only, Generate 10 images ·** `app.py`

**2026-07-01 · nickpelectrical · Sync prompts from iwat Perchance export; fix 10-image batch ·** `app.py`

**2026-07-01 · nickpelectrical · Restore princess private page to last working state (f8e6d78) ·** `app.py`

**2026-07-01 · nickpelectrical · Perchance-only private page: real engine iframe + capture ·** `app.py`

**2026-07-01 · nickpelectrical · Revert to simple 10×1 generate flow (2–3 min estimate) ·** `app.py`

**2026-07-01 · nickpelectrical · Retry each preview on 429; longer pauses to finish all 10 ·** `app.py`

**2026-07-01 · nickpelectrical · Fix Pollinations 429: sequential gen with longer rate-limit backoff ·** `app.py`

**2026-07-01 · nickpelectrical · Fix blank previews: use relative /media/previews URLs on percfectai.com ·** `app.py`

**2026-07-01 · nickpelectrical · Speed up private princess generate: 3 parallel batches of 2 ·** `app.py`

**2026-07-01 · nickpelectrical · Gate princess APIs; confirm server-side gen (no Playwright/iframe) ·** `app.py`

**2026-07-01 · nickpelectrical · Fix private generator: drop broken Perchance bootstrap, use server gen ·** `app.py`

**2026-07-01 · nickpelectrical · Pass safe=false to Pollinations so princess gen matches Perchance ·** `app.py`

**2026-07-01 · nickpelectrical · Allow login with email address ·** `app.py`

**2026-07-01 · nickpelectrical · Remove Playwright; private page uses Pollinations batch + ZIP download ·** `app.py`

**2026-07-01 · nickpelectrical · Get all 10 previews: 5 sequential chunks of 2 images ·** `app.py`

**2026-07-01 · nickpelectrical · Fix generate: sequential 1-image requests (private + public) ·** `app.py`

**2026-07-01 · nickpelectrical · Fix generate timeout: parallel single-image API calls ·** `app.py`

**2026-07-01 · nickpelectrical · Fix /percfectslutstudios trailing slash 404 ·** `app.py`

**2026-07-01 · nickpelectrical · Private subpage URL: /percfectslutstudios only ·** `app.py`

**2026-07-01 · nickpelectrical · Add unlisted Perfect Princess subpage (URL-only, iwat UI) ·** `app.py`

**2026-07-01 · nickpelectrical · Switch Pictures 2.0 generate to Pollinations path (reliable, 10 images) ·** `app.py`

**2026-07-01 · nickpelectrical · Studio: hidden "secret sauce" style prompts (GTA V / concept-art vibe) ·** `app.py`

**2026-06-30 · nickpelectrical · Take the princess generators down + fix broken deploys ·** `app.py`

**2026-06-30 · nickpelectrical · Fix Playwright Chromium install; login-only princess page ·** `app.py`

**2026-06-30 · nickpelectrical · Fix 500: is_adult column missing in Supabase, use birthday only ·** `app.py`

**2026-06-30 · nickpelectrical · Remove orphaned except in princess_batch ·** `app.py`

**2026-06-30 · nickpelectrical · Fix syntax error in princess_batch that broke deploy ·** `app.py`

**2026-06-30 · nickpelectrical · Fix gunicorn asyncio + JSON errors on princess-batch auth ·** `app.py`

**2026-06-30 · nickpelectrical · Fix adult check maybe_single; log princess-batch errors ·** `app.py`

**2026-06-30 · nickpelectrical · Ship Playwright princess batch to percfectpictures2. ·** `app.py`

**2026-06-30 · nickpelectrical · Chatroom moderation: rate-limit, word/link filter, report + admin delete ·** `app.py`

**2026-06-30 · nickpelectrical · Add community chatroom ("The Lounge") with character fights ·** `app.py`

**2026-06-30 · nickpelectrical · Stripe: idempotent credit grant — fix double-credit / refresh-farm ·** `app.py`

**2026-06-30 · nickpelectrical · Character: Restyle button in the roster (outfit swap) ·** `app.py`

**2026-06-30 · nickpelectrical · Select → Generate → Download on percfectai.com ·** `app.py`

**2026-06-30 · nickpelectrical · Simplify princess page: dropdown + one Generate call ·** `app.py`

**2026-06-30 · nickpelectrical · Fix princess generate errors: timeout, auth, and UX ·** `app.py`

**2026-06-30 · nickpelectrical · Fix princess name handling for batch generate ·** `app.py`

**2026-06-30 · nickpelectrical · Fix princess previews not appearing after Generate click ·** `app.py`

**2026-06-30 · nickpelectrical · Deploy princess paywall studio with hidden engine frame ·** `app.py`

**2026-06-30 · nickpelectrical · Add Percfect Pictures 2.0 paywall page with batch Perchance generation ·** `app.py`

**2026-06-30 · nickpelectrical · Arena: user-picked video length (6/10/15s), paid per second ·** `app.py`

**2026-06-30 · nickpelectrical · Fix: add /percfectpictures2.0 route (was missing from last commit) ·** `app.py`

**2026-06-30 · nickpelectrical · Add /percfectpictures2.0 page with free preview + credit unlock flow ·** `app.py`

**2026-06-29 · nickpelectrical · Studio: batch (10 images) + 6-way split-screen prompt wrapper ·** `app.py`

**2026-06-29 · nickpelectrical · Fix fal queue polling to use status_url from API response ·** `app.py`

**2026-06-29 · nickpelectrical · Studio: real loading spinner + clear image-error/credit messaging ·** `app.py`

**2026-06-29 · nickpelectrical · Arena: custom backgrounds (preset / describe / upload) ·** `app.py`

**2026-06-29 · nickpelectrical · Character finalize: generate the 3 extra shots concurrently ·** `app.py`

**2026-06-28 · nickpelectrical · Kodi v1.3.0: Perchance + fal sections, fal FLUX Schnell backend ·** `app.py`

**2026-06-28 · nickpelectrical · Fix iPhone HEIC uploads + ship pose shots, photo refinement, loading UI ·** `app.py`

**2026-06-27 · nickpelectrical · Split character build to avoid proxy timeout ·** `app.py`

**2026-06-27 · nickpelectrical · Percfect Characters: 1-shot → approve → build other 3 + 360 ·** `app.py`

**2026-06-27 · nickpelectrical · Percfect Characters v2: saved roster, The Arena, paywalled downloads ·** `app.py`

**2026-06-27 · nickpelectrical · Add Percfect Characters page (/studios/percfectcharacter) ·** `app.py`

**2026-06-26 · nickpelectrical · App-style Kodi launcher and Perchance-only images ·** `app.py`

**2026-06-26 · nickpelectrical · TV phone prompt relay API and 480p video default ·** `app.py`

**2026-06-26 · nickpelectrical · Fix Kodi QR connect: mark session activated on phone signup ·** `app.py`

**2026-06-25 · nickpelectrical · Add self-ping keep-alive thread so Render free tier never idles ·** `app.py`

**2026-06-25 · nickpelectrical · Add Percfect Pictures — free txt2img page via Pollinations.ai ·** `app.py`

**2026-06-25 · nickpelectrical · Add Post to X sharing for images and videos ·** `app.py`

**2026-06-25 · nickpelectrical · Add Offers section with promo code redemption ·** `app.py`

**2026-06-25 · nickpelectrical · Rebuild account settings as full profile and billing hub ·** `app.py`

**2026-06-25 · nickpelectrical · Native princess generator + fix auth through Vercel proxy ·** `app.py`

**2026-06-25 · nickpelectrical · Fix Princesses launcher and Settings page reliability ·** `app.py`

**2026-06-25 · nickpelectrical · Expand settings: credits display, buy more, support links, DOB ·** `app.py`

**2026-06-25 · nickpelectrical · Add account settings page — update email, DOB, password ·** `app.py`

**2026-06-25 · nickpelectrical · Add Percfect Princesses page with Perchance embed, navbar link, and promo banner ·** `app.py`

**2026-06-25 · nickpelectrical · Phase 2: img2img drop on web, Kodi photo picker + auto-save ·** `app.py`

**2026-06-25 · nickpelectrical · Fix Kodi Fire Stick install: repo, urllib addon, API duration ·** `app.py`

**2026-06-25 · nickpelectrical · Fix xAI video generation and registration form ·** `app.py`

**2026-06-25 · nickpelectrical · Fix xAI image model: grok-2-image-1212 deprecated, use grok-imagine-image ·** `app.py`

**2026-06-25 · nickpelectrical · Fix Kodi datetime timezone error + wrap in try/except ·** `app.py`

**2026-06-25 · nickpelectrical · Fix image model name + move video progress bar above output ·** `app.py`

**2026-06-25 · nickpelectrical · Add Kodi add-on + TV activation flow ·** `app.py`

**2026-06-25 · nickpelectrical · Proper signup form: email, field errors, shake validation, no field clearing ·** `app.py`

**2026-06-25 · nickpelectrical · Fix registration: server-side password validation + error handling + IP anti-abuse ·** `app.py`

**2026-06-25 · nickpelectrical · Free signup: 10 images + 6 video seconds (1 free video) ·** `app.py`

**2026-06-25 · nickpelectrical · Duration picker, drag-drop upload, pricing copy, video seconds system ·** `app.py`

**2026-06-25 · nickpelectrical · Fix pricing: $1=10 images+6sec video, show seconds on buy page ·** `app.py`

**2026-06-25 · nickpelectrical · Inline CSS (no static file dep), fix async Aurora video polling ·** `app.py`

**2026-06-25 · nickpelectrical · Add hero, prompt pills, shimmer loader, gallery section, keyboard shortcut ·** `app.py`

**2026-06-25 · nickpelectrical · Add WhiteNoise to serve static files reliably on Render ·** `app.py`

**2026-06-25 · nickpelectrical · Fix video model name (aurora), add is_admin to skip credit checks ·** `app.py`

**2026-06-25 · nickpelectrical · Fix register crash: empty birthday string invalid for date column ·** `app.py`

**2026-06-24 · nickpelectrical · Studios open to all, auth modal replaces signup page ·** `app.py`

**2026-06-24 · nickpelectrical · Fix timezone-aware datetime crash on dashboard load ·** `app.py`

**2026-06-24 · nickpelectrical · Fix register insert ·** `app.py`

**2026-06-24 · nickpelectrical · Initial PercfectStudios app — Flask, xAI, Supabase, Stripe ·** `app.py`
