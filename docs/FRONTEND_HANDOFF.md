# Qavelys Frontend Handoff

## 1. Project Status

Qavelys is a working B2-backed generative media origin built for the Backblaze
Generative Media Hackathon.

Final brand:

- Name: Qavelys
- Pronunciation: KAV-eh-liss
- Tagline: Generate once. Serve from B2.
- Repository: `https://github.com/mystiquemide/qavelys`

**Backend and frontend are both complete and verified.** The product UI lives in
`frontend/` (Vite + React + TypeScript + Tailwind v4). The server-rendered
`/judge/{run_id}` route remains the full HTML run report.

Do not rewrite the backend or replace its API contracts unless a product
requirement cannot be met otherwise.

## 2. Product in One Sentence

When an application requests a missing media key, Qavelys generates candidates
through Genblaze and NVIDIA, validates them, stores the complete run in
Backblaze B2, promotes one final asset, and serves all later requests from B2.

## 3. What Was Built (frontend milestone)

### Routes

| Route | Purpose |
|---|---|
| `/` | Landing: thesis, pipeline, verified proof strip, CTAs |
| `/studio` | Origin studio: seed load, mint key, generate, cache HIT, evidence, history |
| `/runs/{run_id}` | Live receipt + integrity checklist |
| `/judge/{run_id}` | Backend HTML run report (path name unchanged; UI says "Run report") |

### Landing (SR-71 section build)

- L1: Good Fella-style fixed nav (Logo · Menu · Open studio) + flyout
- L2: Asymmetric hero with real B2 seed media (no cards, no Unsplash)
- L3: How it works (four open hairline rows)
- L4: Proof strip (real seed facts only)
- L5: Footer CTA + GitHub link
- L6: Full-page review pass

### Origin Studio

- Preloads verified seed from B2 (`HIT`, no provider spend)
- Modes: Product / Lifestyle / Social → unique `session-*.png` keys
- **Generate asset** uses `/assets/{key}`; all proof and cache reads use the
  non-generating `/api/assets/{key}` route
- Production generation requires a bearer access code entered in the Studio;
  the code is never embedded in frontend source or build output
- Evidence rail, timeline, integrity checks, history list
- **Trust fixes:** mint/mode change clears proof; `loadedKey` for captions;
  no stale HIT/VERIFIED while generating; **Retry generate** on failure;
  `error_type` on failed history rows (requires backend with latest `list_runs`)

### Receipt

- Live `/api/runs/{id}` + `/api/verify/{id}`
- Final image when completed; open run report link

### Tooling and proof

- Playwright e2e: landing, studio seed HIT, mint clears HIT, receipt, CTA nav
  (desktop 1280 + mobile 390 Chromium viewport)
- Screenshots in `docs/screenshots/`
- Frontend CI: `.github/workflows/frontend-ci.yml` (lint, dependency audit,
  build, and deterministic desktop/mobile Playwright)
- Backend CI: `.github/workflows/backend-ci.yml` (pytest, bandit, secret scan)
- Audits: `docs/HALLMARK_AUDIT.md`, `docs/WEBSITE_UX_AUDIT.md`
- Dry-run report: `docs/DRY_RUN_REPORT.md`
- Design plan: `docs/FRONTEND_PLAN.md`, `docs/SR71_LANDING.md`

## 4. Verified Backend Evidence

Latest complete proof run (seed / no-cost UI preload):

| Field | Value |
|---|---|
| Asset key | `demo/curl-e2e-fixed-20260729112509.png` |
| Run ID | `3a6e355e-84ee-4049-9a51-96962a5b11b7` |
| First request | `MISS-GENERATED` |
| Second request | `HIT` |
| Final asset | Valid 1328x800 RGB PNG |
| Bytes | `423818` |
| SHA-256 | `e50c57262c5a365df90a21bd1288f6171b6bc595a13eb7fb20c5d4bea045f444` |
| Provider | `nvidia-image` |
| Model | `black-forest-labs/flux.2-klein-4b` |
| Winner | `candidate_2` |
| Reject count | `1` |
| Verification | All checks passed |

Live generate dry-run (API path, 2026-07-29):

| Field | Value |
|---|---|
| Asset key | `demo/session-dryrun-20260729150521.png` |
| Run ID | `5000dd80-7d5b-4875-864a-3a31188aca58` |
| First request | `MISS-GENERATED` (~42s) |
| Second request | `HIT` |
| Verification | All checks passed |

Verified failure sample for error UI:

| Field | Value |
|---|---|
| Run ID | `2f91024f-7c1b-4e92-b210-bab399e1d2da` |
| Status | `failed` |
| Error type | `provider_failure` |

## 5. Local Setup

### Backend

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
# Prefer --reload during UI work so list_runs error_type and other changes apply
```

Credentials live in `.env.local` (never commit). See `.env.example`.

### Frontend

```bash
cd frontend
npm install
npm run dev
# http://127.0.0.1:5173 — proxies /health /assets /api /judge /openapi.json
```

### Checks

```bash
# backend
.\.venv\Scripts\python -m pytest -q

# frontend
cd frontend && npm run build
# e2e (both servers running)
cd frontend && npm run test:e2e
```

Current known green results: **49** backend tests; frontend lint, zero-vulnerability
production dependency audit, production build, and 18 deterministic Playwright tests.

## 6. API Contract

Base URL local: `http://127.0.0.1:8000` (browser uses relative paths only).

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Secret-safe readiness |
| `GET` | `/assets/{key}` | B2 hit or generate on miss |
| `GET` | `/api/assets/{key}` | Read final B2 object only; never generate |
| `GET` | `/api/runs?limit=20` | Recent completed and failed runs (+ `error_type` when present) |
| `GET` | `/api/runs/{run_id}` | Canonical run receipt |
| `GET` | `/api/verify/{run_id}` | Recompute receipt and artifact integrity |
| `GET` | `/judge/{run_id}` | Human-readable run report HTML |
| `GET` | `/openapi.json` | Machine-readable API definition |

Successful `/assets/{key}` headers:

| Header | Meaning |
|---|---|
| `X-Origin-Cache` | `MISS-GENERATED` or `HIT` |
| `X-Origin-Run-Id` | Run identifier |
| `X-Origin-Asset-SHA256` | Final asset digest |
| `X-Origin-Provider` | Generation provider |
| `X-Origin-Model` | Generation model |
| `X-Origin-Manifest-Key` | Genblaze manifest path in B2 |
| `X-Origin-Quality-Winner` | Promoted candidate |
| `X-Origin-Reject-Count` | Stored non-winner count |
| `X-Origin-Receipt` | Receipt API route |

Expected errors: `400` invalid key · `404` no rule · `429` rate limit (+ `Retry-After`) · `502` B2/provider (may include run id + receipt).

Generation authentication errors: `401` missing access code · `403` incorrect
access code · `503` required authentication is not configured. The Studio sends
the entered code only to `/assets/{key}` as a bearer token.

## 7. Asset-Key Rules

Allowed prefixes: `product/`, `demo/`, `social/`.

```text
product/{single-segment-name}.png
demo/{single-segment-name}.png
social/{single-segment-name}.png
```

Studio mints unique keys after explicit user action:

```text
{prefix}session-{timestamp}-{random}.png
```

Do not demo generation with a key that already exists if you need a MISS path.

## 8. Honest Product Language

Use: generative media origin · B2-backed asset request · media validation ·
deterministic candidate selection · verifiable run receipt · generated once,
served from B2.

Do not claim: full S3 protocol · signed S3 proxy · multi-provider fallback ·
AI visual-quality scoring · semantic prompt scoring · cryptographically signed
receipts.

UI copy says **Run report** for `/judge/{id}` (not "judge").

## 9. Design System (shipped)

| Token | Value |
|---|---|
| Background | `#EEEAE4` |
| Text | `#141314` |
| Brand | `#FB460D` |
| OK | `#1F7A4C` |
| Danger | `#C0392B` |
| Fonts | DM Sans + Geist Mono |

Open canvas, hairlines, solid brand CTAs, no nested marketing cards, no
Unsplash as product media.

Brand mark: media frame + origin Q (`frontend/public/favicon.svg`, `BrandMark`).

## 10. Acceptance Criteria (status)

| Criterion | Status |
|---|---|
| Nontechnical user understands without README | Met (landing) |
| Verified run without external providers | Met (seed preload) |
| Fresh explicit request can MISS-GENERATED | Met (API + studio generate) |
| Repeat request HIT | Met |
| Real image, headers, receipt, verify | Met |
| History completed + failed | Met |
| Required UI states | Met for primary flows |
| No secrets in browser | Met |
| Paid generation requires access code | Met |
| No production localhost default | Met (relative paths) |
| Desktop/mobile screenshots | Met (`docs/screenshots/`) |
| Playwright primary flow | Met |
| Frontend build and browser tests in CI | Met (`frontend-ci.yml`) |
| memory.md + commit + push | Required at each milestone |

## 11. Boundaries

- Do not deploy without MystiqueMide's explicit approval.
- Do not apply B2 lifecycle deletion rules without approval.
- Do not rename or migrate the existing B2 bucket.
- Do not alter historical run IDs or receipts.
- Keep commits authored only by MystiqueMide
  `<splashmediahub@gmail.com>`, with no AI co-author metadata.

## 12. Useful Files

| File | Purpose |
|---|---|
| `README.md` | Overview, setup, screenshots, demo path |
| `frontend/` | Product UI source |
| `docs/DESIGN.md` | Original product UI direction |
| `docs/FRONTEND_PLAN.md` | Screen plan and design system extract |
| `docs/SR71_LANDING.md` | Landing section gates |
| `docs/WEBSITE_UX_AUDIT.md` | UX audit + verification pass |
| `docs/HALLMARK_AUDIT.md` | Anti-slop design audit |
| `docs/DRY_RUN_REPORT.md` | Live miss/hit dry-run |
| `docs/ARCHITECTURE.md` | Backend architecture |
| `docs/BACKEND_RUNBOOK.md` | Operations |
| `docs/SECURITY.md` | Limits and risks |
| `rules.json` | Generation rules |
| `backend/app/main.py` | HTTP routes |
| `backend/app/judge.py` | Run report HTML |
| `memory.md` | Decisions and checkpoints |

## 13. Remaining Optional Work

- Record a 90-second demo video (landing → mint → generate → HIT → verify).
- Receipt page: proof-above-fold emphasis (image secondary).
