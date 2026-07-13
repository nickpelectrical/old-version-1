# Integration board (reconvene template)

Use after Wing A + Wing B finish. Orchestrator skill: `percfect-stack-triage`.

## Incident

- Nick symptom:
- Window:
- Live Render commit:
- Live homepage status:

## Wing A — Render + GitHub/code

- Top errors:
- Job timelines:
- Code root cause / patch:

## Wing B — Supabase + Vercel

- generation_jobs / storage / auth:
- Homepage / Vercel:
- DDL or deploy needed:

## Seams (must fill)

| Seam | Status OK/BAD | Evidence | Fix owner |
|------|---------------|----------|-----------|
| GitHub → Render | | | Code / deploy |
| Render → Supabase | | | Supabase master + Backend |
| **Stripe → wallet (pay → credits)** | | | Wing A webhook + Wing B DB |
| Browser → job poll | | | Code master |
| Vercel homepage → Studio / buy | | | Supabase/Vercel master |
| Cross-area other | | | joint |

## Single recommended next action

1.
2. Deploy? Nick yes required.
