# CHANGE HISTORY — 01_PHOTOS_BACKEND

**Auto-built from git** · 61 commits

Regenerate: `python3 scripts/build_handoff_history.py`

New agent work → `sessions/YYYY-MM-DD_AGENTNAME_LANE.md` (see README.md).

---

**2026-07-13 · nickpelectrical · Restore Jul 10 character prompts + facing forward. ·** `studio_task_handlers.py`

**2026-07-13 · nickpelectrical · Fix Percfect Precision: first search result + 1:1 xAI framing. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision: prompt box is Google-only; xAI never receives it. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision: prompt box for Google only; gen is photo-only character prompt. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision: a portrait of {prompt}; first search hit is the ref. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Precision web search: restore a portrait of "{prompt}". ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Percfect Precision: fetch seed → show in ref slot → auto-generate. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Restore Percfect Precision search: picture of {prompt}. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters pack: L/R/back reference is the approved front only. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters page: say Outfit, not Version. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Clarify refine is optional fix only — front facing is automatic. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: front view facing forward; clarify edit/version wording. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: one reference photo only. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: square without stretch — no forced API aspect on refs. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Characters: lock all gens to 1:1 only (force_aspect). ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Stop mutating/stretching reference photos on upload and Characters. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Photos default size Auto: xAI auto for text, omit aspect on ref edits. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Fix Photos single gen, batch ×5/×10, and reference slot → prompt mapping. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Speed up all xAI gens: fail-fast image, multi-key, adaptive video poll (GO). ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Ship PERCFECT CHARACTERS board: Start building, Precision, pack 40. ·** `credit_wallet.py`, `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Fix Photos: show finished results and restore page gallery. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Threedom: GTA trading cards with official P-crown logo. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Harden photo generation: rehost refs, explicit image keys, edit fallbacks. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Batch of 10: parallel across all xAI keys with explicit per-request keys. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Round-robin all xAI keys for photo gen — stop pinning every job to key #0. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Faster photo batch of 10 via single multi-image API call; add size chips. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Ship mock-based live pages: Photos (size option), Videos, Characters, Hub, Home. ·** `studio_task_handlers.py`

**2026-07-12 · nickpelectrical · Fix Stripe checkout to charge UI pack amounts; unstick princess from Stripe. ·** `credit_wallet.py`

**2026-07-11 · nickpelectrical · Ship Photos 3-ref + Video single start frame ·** `credit_wallet.py`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Drop prop tier: Version change is always full look at 10 credits ·** `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Fix Version 2 restyle: flatten job results so UI sees character ·** `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Version rules: prop 5 same card, outfit Version 2 same card, split +360 for 30 ·** `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Character multi-ref photos: 2 credits each, @Image N prompts, max 7 ·** `credit_wallet.py`, `studio_task_handlers.py`

**2026-07-11 · nickpelectrical · Launch Motion overlay v2: multi-color stage + master skeletal retarget ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Think smarter: search a portrait of "prompt"; quiet UI ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Unified credits; fix rename; Version 2 look tiers (5/10) ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix character gen wallet + Motion file picker ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Tune Super accuracy for real/named characters blocked on text ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Add Super accuracy character redo (5 credits, web picture seed) ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix character Version 2: store looks without missing DB columns ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Outfit/accessories as character versions (v1/v2), 4 credits, not new roster ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion character: preview first photo (1 credit) before 50-credit pack ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Harden skeletal overlay end-to-end ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix skeletal overlay failing immediately: durable extract assets ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Fix dual skeletal overlay: real 2-body tracks + both skeletons on stage ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion background: 3 timed refs for photo fill (start/mid/end) ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion character: 3 timed refs, face-first (never lead with faceless end) ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion character seed: sharper identity for Character generate-one ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion extract pack: call Character page handlers only ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion backgrounds: photo fill-in-the-blanks → library + Arena ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Revert custom character prompt rewrites; use Character page prompts only ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion pack: square white-card prompt + 1:1 dimensions ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion extract build: full 50-credit character pack ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion: real skeletal overlay — analyze character shot + map to motion track ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: build character from extract + fill BG still for Arena ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: fix empty layover — always paint character on plate ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Arena: restore Other interactions + Lewd random as chips ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Motion 4.5: async track, extract/stage map, skeletal layover ·** `studio_task_handlers.py`

**2026-07-10 · nickpelectrical · Central studio task handler registry for all generation types ·** `studio_task_handlers.py`

**2026-07-09 · nickpelectrical · Video costs 6 credits per second; images stay 1 credit ·** `credit_wallet.py`

**2026-07-08 · nickpelectrical · Unified credit wallet with session passes and monthly subscriptions ·** `credit_wallet.py`
