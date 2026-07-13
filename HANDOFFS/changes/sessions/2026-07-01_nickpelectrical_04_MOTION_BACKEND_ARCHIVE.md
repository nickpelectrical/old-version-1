# ARCHIVE SESSION — nickpelectrical — 04_MOTION_BACKEND — 2026-07

**Agent:** nickpelectrical (from git author)
**Lane:** 04_MOTION_BACKEND
**Commits this month:** 326

---

**2026-07-13 · Restore Jul 10 character prompts + facing forward.**

**2026-07-13 · Fix Percfect Precision: first search result + 1:1 xAI framing.**

**2026-07-13 · Prompt guard: no one touches prompts without Nick's password.**

**2026-07-13 · Prompt guard: Nick edits prompts and crop code himself — agents never.**

**2026-07-13 · Prompt guard: no password exists — agents never edit prompts or crop code.**

**2026-07-13 · Prompt guard: need Nick password to edit prompts or crop code.**

**2026-07-13 · Admin banner: NO ONE TOUCHES MY PROMPTS EVER + code guard comment.**

**2026-07-13 · Revert crop/aspect prompt guard change — do not touch without owner approval.**

**2026-07-13 · Characters 1:1: API + letterbox only — stop injecting ratio into prompt.**

**2026-07-13 · Jul 10 character prompt + facing forward on Start building.**

**2026-07-12 · Precision: prompt box is Google-only; xAI never receives it.**

**2026-07-12 · Precision: prompt box for Google only; gen is photo-only character prompt.**

**2026-07-12 · Precision: a portrait of {prompt}; first search hit is the ref.**

**2026-07-12 · Precision web search: restore a portrait of "{prompt}".**

**2026-07-12 · Percfect Precision: fetch seed → show in ref slot → auto-generate.**

**2026-07-12 · Restore Percfect Precision search: picture of {prompt}.**

**2026-07-12 · Characters pack: L/R/back reference is the approved front only.**

**2026-07-12 · Characters page: say Outfit, not Version.**

**2026-07-12 · Clarify refine is optional fix only — front facing is automatic.**

**2026-07-12 · Characters: front view facing forward; clarify edit/version wording.**

**2026-07-12 · Characters: one reference photo only.**

**2026-07-12 · Characters: square without stretch — no forced API aspect on refs.**

**2026-07-12 · Characters: lock all gens to 1:1 only (force_aspect).**

**2026-07-12 · Stop mutating/stretching reference photos on upload and Characters.**

**2026-07-12 · Photos default size Auto: xAI auto for text, omit aspect on ref edits.**

**2026-07-12 · Fix Photos single gen, batch ×5/×10, and reference slot → prompt mapping.**

**2026-07-12 · Speed up all xAI gens: fail-fast image, multi-key, adaptive video poll (GO).**

**2026-07-12 · Ship PERCFECT CHARACTERS board: Start building, Precision, pack 40.**

**2026-07-12 · Fix Photos: show finished results and restore page gallery.**

**2026-07-12 · Threedom: GTA trading cards with official P-crown logo.**

**2026-07-12 · Harden photo generation: rehost refs, explicit image keys, edit fallbacks.**

**2026-07-12 · Batch of 10: parallel across all xAI keys with explicit per-request keys.**

**2026-07-12 · Round-robin all xAI keys for photo gen — stop pinning every job to key #0.**

**2026-07-12 · Faster photo batch of 10 via single multi-image API call; add size chips.**

**2026-07-12 · Ship mock-based live pages: Photos (size option), Videos, Characters, Hub, Home.**

**2026-07-12 · Ship job-poll hang fix + D-box P0 ops pack.**

**2026-07-12 · Image gen: real fail-fast — no stacked timeouts past 1 minute.**

**2026-07-12 · Arena two-male slap line: outraged delivery + shocked other party.**

**2026-07-12 · Arena: male+male intimate chips resolve to slap, not heat.**

**2026-07-12 · Arena Hug: male+male uses the slap line, not heated hug.**

**2026-07-12 · Arena High Five: male+male is only a plain high five.**

**2026-07-12 · Arena High Five heated: M+F or F+F only, never male+male.**

**2026-07-12 · Arena High Five: heated prompt only for male+female pairs.**

**2026-07-12 · Arena: update High Five action prompt text.**

**2026-07-12 · Arena: fix High Five spelling affait → affair.**

**2026-07-12 · Arena: High Five exact original action string.**

**2026-07-12 · Arena: restore High Five action text as before.**

**2026-07-12 · Arena: accurate interactions + matching backgrounds; fix hug typos.**

**2026-07-12 · Align support product facts with Characters Precision + outfit rules.**

**2026-07-12 · Remove CRITICAL wording from character pose prompts.**

**2026-07-12 · Characters pack angles: plain left / right / about-face prompts.**

**2026-07-12 · Fix ref photo stretch look: contain preview; preserve AR on upload.**

**2026-07-12 · Stop stretching referenced Photos: never force aspect_ratio on edits.**

**2026-07-12 · Photos size: default Auto chip; click again or re-click ratio to return.**

**2026-07-12 · Photos: empty prompt + any ratio allowed; auto remake is resize/upscale 8k.**

**2026-07-12 · Photos: allow empty prompt when a style chip is selected.**

**2026-07-12 · Photos: empty prompt + refs auto-fill remake line for size (no stretch).**

**2026-07-12 · Studios page: rename Hub → Studios and fix card artwork.**

**2026-07-12 · Ship Photos three-column board with split 4/6/8 and batch 5/10.**

**2026-07-12 · Fix Arena 500 and launch full-page Colosseum stage.**

**2026-07-12 · Add full-page Arena stage prototype at /proto/arena.**

**2026-07-12 · Fix buy-credits Stripe: public return URLs, promo ladder, sub metadata.**

**2026-07-12 · Make promo codes a coherent private wallet ladder.**

**2026-07-12 · Fix Stripe checkout to charge UI pack amounts; unstick princess from Stripe.**

**2026-07-12 · Add all-princesses picker prototype at /proto/princesses.**

**2026-07-12 · Alias /studios/photos|videos and bust studio_jobs cache.**

**2026-07-12 · Bind each person to their own API key only — no cross-person fallthrough.**

**2026-07-12 · Hard-separate chat, voice, and image API keys — no mixing.**

**2026-07-12 · Each speech agent uses only its own API key — no borrow, no image pool.**

**2026-07-12 · Keep speech on dedicated keys; only image/video shuffle XAI_API_KEYS.**

**2026-07-12 · Rotate API keys for Vanessa chat, TTS, and image gen across the full pool.**

**2026-07-12 · Speed up photo generation: fast model first, fail-fast on errors.**

**2026-07-12 · Backend maps ref emojis to <IMAGE_N> for photo generate and batch.**

**2026-07-12 · Image/video generate: prefer all-models keys and try model id fallbacks.**

**2026-07-12 · Prefer all-models API key and wider model fallbacks for Vanessa/Sal.**

**2026-07-12 · Vanessa speaks with Grok Ara voice; fix Mira Talk mic.**

**2026-07-12 · Ship Vanessa as speech personal assistant (Talk + Speak + portrait).**

**2026-07-12 · Fix Sal (grok-4.3 path) and log agent issues to GROK_AGENT_REPORTS.md for Grok Build.**

**2026-07-12 · Hide Vanessa/Mira from non-admins: 404 API and no public homepage mount.**

**2026-07-12 · Expose is_admin on session-info for homepage Vanessa bootstrap.**

*… and 246 more — see [HISTORY_04_MOTION_BACKEND.md](../HISTORY_04_MOTION_BACKEND.md)*