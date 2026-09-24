# CHANGE HISTORY — 01_PHOTOS_FRONTEND

**Auto-built from git** · 75 commits

Regenerate: `python3 scripts/build_handoff_history.py`

New agent work → `sessions/YYYY-MM-DD_AGENTNAME_LANE.md` (see README.md).

---

**2026-07-12 · nickpelectrical · Ship job-poll hang fix + D-box P0 ops pack. ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Characters: square without stretch — no forced API aspect on refs. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Fix ref photo stretch look: contain preview; preserve AR on upload. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos: never write resize/style engine text into the prompt box. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Stop stretching referenced Photos: never force aspect_ratio on edits. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos size: default Auto chip; click again or re-click ratio to return. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos: empty prompt + any ratio allowed; auto remake is resize/upscale 8k. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos: allow empty prompt when a style chip is selected. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos: empty prompt + refs auto-fill remake line for size (no stretch). ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos default size Auto: xAI auto for text, omit aspect on ref edits. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Fix Photos single gen, batch ×5/×10, and reference slot → prompt mapping. ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Speed up all xAI gens: fail-fast image, multi-key, adaptive video poll (GO). ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Ship Videos board layout like Photos; hide empty bottom library. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos advanced column: label Advanced settings, not library. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Ship Photos three-column board with split 4/6/8 and batch 5/10. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos gallery CSS + logbook for finish fix. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Fix Photos: show finished results and restore page gallery. ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Alias /studios/photos|videos and bust studio_jobs cache. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Speed up photo generation: fast model first, fail-fast on errors. ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos: click a filled ref pic to drop two emojis into the prompt at the cursor. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Photos references match Characters: 📸1–3, paste fills slots, no sticky gimmick. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Faster photo batch of 10 via single multi-image API call; add size chips. ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Restart design: Colosseum Arena, multi-hue pages, keep all chips ·** `templates/percfectstudios.html`

**2026-07-12 · nickpelectrical · Threedom: GTA trading cards with official P-crown logo. ·** `static/js/studio_jobs.js`

**2026-07-12 · nickpelectrical · Harden photo generation: rehost refs, explicit image keys, edit fallbacks. ·** `static/js/studio_jobs.js`

**2026-07-11 · nickpelectrical · Ship Photos 3-ref + Video single start frame ·** `templates/percfectstudios.html`

**2026-07-11 · nickpelectrical · Fix Version 2 restyle: flatten job results so UI sees character ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Repair Characters page: remove poll hack, fix job client, restore pack vars ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Stop website job poll from ever hitting API-key endpoint ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Fix character gen "API key required" job poll fallback ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Library pickers for Characters + Videos; full-screen sidebar clicks ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Fix live 404s: serve Photos/Videos under /percfectstudios/* ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Spell product names PERCFECT everywhere (not Perfect) ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Split studios into dedicated pages: PERCFECT PHOTOS, PERCFECT VIDEOS, Characters, Arena, Motion ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Library popup is the character/photo/background picker ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Studio: library sidebar for photo refs and video extend ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Add user-only library sidebar across Studio, Arena, Motion ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Async generation jobs: 5 parallel slots + xAI key pool ·** `static/js/studio_jobs.js`, `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Fix Studios extend JS load and animate-this default for image-to-video ·** `templates/percfectstudios.html`

**2026-07-10 · nickpelectrical · Harden skeletal overlay end-to-end ·** `static/js/studio_jobs.js`

**2026-07-10 · nickpelectrical · Scale studio to 15 parallel task operators (single config bump) ·** `static/js/studio_jobs.js`

**2026-07-10 · nickpelectrical · Central studio task handler registry for all generation types ·** `static/js/studio_jobs.js`

**2026-07-10 · nickpelectrical · Fix stuck jobs: 5 inline workers on web (5-key mode) ·** `static/js/studio_jobs.js`

**2026-07-10 · nickpelectrical · Scale studio to 100 parallel slots via Postgres queue + worker fleet ·** `static/js/studio_jobs.js`

**2026-07-08 · nickpelectrical · BYO extend visible everywhere; async motion analysis polling ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Studios: saved library at bottom, video below image ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Add paste URL and clipboard support to all drop zones ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Studios feature pass: preview, edit, extend, video progress ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Put video extend inside Studios video panel ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Batch gallery: preview actions + checkbox multi-download ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Studios batch gallery: preview, select, download bar ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Unify extend: one script, one input variable ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Extend BYO video like image uploads — data URI to xAI ·** `templates/percfectstudios.html`

**2026-07-08 · nickpelectrical · Studios extend UI + bring-your-own video extend ·** `templates/percfectstudios.html`

**2026-07-06 · nickpelectrical · Add extend-video UI to the studio page ·** `templates/percfectstudios.html`

**2026-07-06 · nickpelectrical · Fix video cost display: show N credits for N seconds ·** `templates/percfectstudios.html`

**2026-07-06 · nickpelectrical · Remove misleading "free" from customer-facing copy ·** `templates/percfectstudios.html`

**2026-07-05 · nickpelectrical · Percper: browser studio iframe, no Pollinations/xAI ·** `templates/percfectstudios.html`

**2026-07-03 · nickpelectrical · Studio + copy tweaks: honest "free" copy, style highlight, None style, real downloads ·** `templates/percfectstudios.html`

**2026-07-01 · nickpelectrical · Studio: hidden "secret sauce" style prompts (GTA V / concept-art vibe) ·** `templates/percfectstudios.html`

**2026-06-29 · nickpelectrical · Studio: batch (10 images) + 6-way split-screen prompt wrapper ·** `templates/percfectstudios.html`

**2026-06-29 · nickpelectrical · Studio: real loading spinner + clear image-error/credit messaging ·** `templates/percfectstudios.html`

**2026-06-27 · nickpelectrical · Percfect Characters v2: saved roster, The Arena, paywalled downloads ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Restore Perchance iframe on princess page + animate/character handoff buttons ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Add Post to X sharing for images and videos ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Native princess generator + fix auth through Vercel proxy ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Phase 2: img2img drop on web, Kodi photo picker + auto-save ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Fix image model name + move video progress bar above output ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Fix register page, Kodi page, video loading bar, gunicorn timeout ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Proper signup form: email, field errors, shake validation, no field clearing ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Duration picker, drag-drop upload, pricing copy, video seconds system ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Add hero, prompt pills, shimmer loader, gallery section, keyboard shortcut ·** `templates/percfectstudios.html`

**2026-06-25 · nickpelectrical · Premium redesign: dark theme, style chips, animate-to-video flow ·** `templates/percfectstudios.html`

**2026-06-24 · nickpelectrical · Studios open to all, auth modal replaces signup page ·** `templates/percfectstudios.html`

**2026-06-24 · nickpelectrical · Initial PercfectStudios app — Flask, xAI, Supabase, Stripe ·** `templates/percfectstudios.html`

**2026-09-24 · Grok-agent · Photos CODE: split chips append to prompt, Edit→ref slot 0, bottom crop tool, logo-clear ·** `templates/percfectstudios.html` `templates/base.html`
