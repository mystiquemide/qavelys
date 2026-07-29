# Demo dry-run report

Date: 2026-07-29  
Environment: local `127.0.0.1:8000` + Vite `127.0.0.1:5173`

## API path (live providers)

| Step | Result |
|---|---|
| Health | OK · B2 + Genblaze configured |
| Seed HIT `demo/curl-e2e-fixed-20260729112509.png` | **HIT** · run `3a6e355e-…` · 423818 bytes |
| Generate miss `demo/session-dryrun-20260729150521.png` | **MISS-GENERATED** · run `5000dd80-7d5b-4875-864a-3a31188aca58` · winner `candidate_1` · ~42.4s · 446159 bytes |
| Same key again | **HIT** · matching bytes |
| Receipt | `status=completed` · provider `nvidia-image` |
| Verify | **verified=true** · all checks pass |
| Vite proxy health + seed | 200 · HIT |
| Runs list | Newest run is dry-run generate |

**Bugs found in API path:** none.

## Playwright smoke

```text
10 passed (desktop + mobile Chromium viewport 390×844)
```

Covers:

- Landing story + CTA + no horizontal overflow  
- Studio seed load + HIT chip  
- Check B2 cache stays HIT  
- Receipt verified seed run  
- Landing CTA → studio navigation  

## Screenshots

Saved under `docs/screenshots/`:

- `landing-desktop.png` / `landing-mobile.png`
- `studio-seed-desktop.png` / `studio-seed-mobile.png`
- `studio-cache-hit-desktop.png` (+ mobile from proof-shots when run)
- `receipt-desktop.png` / `receipt-mobile.png`

## Product UI notes

No code defects found that blocked seed → HIT → receipt.  
Generate path validated at API layer (~42s); Playwright intentionally uses seed/HIT only to avoid burning provider quota in CI.

## How to re-run

```bash
# terminals: backend :8000, frontend :5173
cd frontend
npm run test:e2e
```
