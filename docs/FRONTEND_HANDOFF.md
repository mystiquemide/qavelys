# Qavelys Frontend Handoff

## 1. Project Status

Qavelys is a working B2-backed generative media origin built for the Backblaze
Generative Media Hackathon.

Final brand:

- Name: Qavelys
- Pronunciation: KAV-eh-liss
- Tagline: Generate once. Serve from B2.
- Repository: `https://github.com/mystiquemide/qavelys`
- Local path: `/root/projects/qavelys`

The backend is complete and verified. The frontend has intentionally not been
built. The existing `/judge/{run_id}` route is a server-rendered proof page,
not the final product interface.

Do not rewrite the backend or replace its API contracts unless a frontend
requirement cannot be met otherwise.

## 2. Product in One Sentence

When an application requests a missing media key, Qavelys generates candidates
through Genblaze and NVIDIA, validates them, stores the complete run in
Backblaze B2, promotes one final asset, and serves all later requests from B2.

## 3. Verified Backend Evidence

Latest complete proof run:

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

Verified failure run:

| Field | Value |
|---|---|
| Run ID | `2f91024f-7c1b-4e92-b210-bab399e1d2da` |
| Status | `failed` |
| Error type | `provider_failure` |
| Receipt verification | Passed |

Use the completed run for initial UI development. It loads from B2 without
calling Groq or NVIDIA.

## 4. Backend Setup

From `/root/projects/qavelys`:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

The local `.env.local` already contains backend credentials on the primary
workspace. Never copy those values into frontend code, browser environment
variables, screenshots, commits, or logs.

Backend checks:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python backend/scripts/check_run_integrity.py \
  3a6e355e-84ee-4049-9a51-96962a5b11b7
```

Current backend result: 43 tests pass and GitHub Backend CI is green.

## 5. API Contract

Base URL for local development: `http://127.0.0.1:8000`

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Secret-safe backend readiness |
| `GET` | `/assets/{key}` | Return a B2 hit or generate on a miss |
| `GET` | `/api/runs?limit=20` | List recent completed and failed runs |
| `GET` | `/api/runs/{run_id}` | Return the canonical run receipt |
| `GET` | `/api/verify/{run_id}` | Recompute receipt and artifact integrity |
| `GET` | `/judge/{run_id}` | Existing human-readable proof page |
| `GET` | `/openapi.json` | Machine-readable API definition |

Successful `/assets/{key}` response headers:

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

Expected errors:

| Status | Meaning |
|---|---|
| `400` | Invalid or disallowed asset key |
| `404` | No generation rule matches the key |
| `429` | Generation rate limit reached, respect `Retry-After` |
| `502` | B2 or provider failure |

A generation failure can include `X-Origin-Run-Id` and `X-Origin-Receipt`.
Show the safe receipt link instead of exposing raw provider details.

## 6. Asset-Key Rules

Allowed prefixes:

- `product/`
- `demo/`
- `social/`

Current generation rules accept PNG keys:

```text
product/{single-segment-name}.png
demo/{single-segment-name}.png
social/{single-segment-name}.png
```

Keys must use ASCII letters, digits, `.`, `_`, `-`, and `/`. Do not send
spaces, encoded slashes, backslashes, empty path segments, `.` or `..`.

Generate a unique key only after explicit user action:

```text
demo/session-{timestamp-or-random-id}.png
```

Do not use `demo/lifestyle.png` as the main showcase key. Once it exists, it
will return `HIT` and cannot demonstrate the first-request generation path.

## 7. Required Frontend Experience

The first screen must be the working product, not a marketing landing page.

Recommended layout:

- Top bar: Qavelys, tagline, backend health indicator.
- Main area: asset preview and a compact request composer.
- Evidence rail: cache state, run ID, provider/model, winner/reject count.
- Run timeline: requested, generated or loaded, stored, verified.
- Run history: recent completed and failed receipts.

Primary workflow:

1. Load the verified existing run without spending provider quota.
2. Let the user choose `Product`, `Lifestyle`, or `Social` as a segmented mode.
3. Generate a valid unique asset key from that mode.
4. Require an explicit `Generate asset` action.
5. Fetch `/assets/{key}` and display the returned image blob.
6. Read the origin response headers.
7. Fetch the run receipt and verification result.
8. Show real B2 object paths and verification checks.
9. Offer `Check B2 cache`, which requests the same key again.
10. Show `HIT` only when the backend actually returns `HIT`.

Do not fake pipeline progress. The API currently returns only when the request
finishes. Use honest states such as `Requesting asset`, `Generation may take
several seconds`, `Loading receipt`, and `Verifying stored artifacts`.

## 8. Required UI States

Implement all of these:

- Backend checking
- Backend unavailable
- Ready with verified existing run
- Awaiting explicit generation
- Generating
- Generated miss
- Stored B2 hit
- Receipt loading
- Verification passed
- Verification failed
- Rate limited with retry time
- No matching rule
- Provider failure with receipt link
- Empty run history
- Image loading failure

Disable repeat generation controls while a request is active.

## 9. Frontend-Backend Connection

Same-origin deployment is strongly preferred.

For local development, configure the frontend dev server to proxy these paths
to `http://127.0.0.1:8000`:

```text
/health
/assets
/api
/judge
/openapi.json
```

Frontend requests should use relative paths such as `/api/runs`, not a
hardcoded localhost production default.

The backend does not currently enable cross-origin browser access. A frontend
deployed on a separate domain will fail unless CORS is added and the required
custom response headers are exposed. Avoid that complexity by deploying the
frontend and API behind one public origin.

## 10. Honest Product Language

Use:

- Generative media origin
- B2-backed asset request
- Media validation
- Deterministic candidate selection
- Verifiable run receipt
- Generated once, served from B2

Do not claim:

- Full S3 protocol compatibility
- Signed S3 proxy support
- Multi-provider fallback
- AI visual-quality scoring
- Semantic prompt-compliance scoring
- Cryptographically signed receipts

The current media validation checks readability, format, dimensions, byte
size, and decoded-pixel limits. When candidates tie on resolution, selection
prefers the smaller valid file. Present that accurately.

## 11. Visual Direction

Use the existing direction in `docs/DESIGN.md`, with these priorities:

- Quiet infrastructure-tool appearance.
- The generated asset is the strongest visual element.
- Compact evidence presentation rather than decorative cards.
- Clear `MISS-GENERATED` and `HIT` states.
- B2 paths and hashes must wrap without horizontal overflow.
- No nested cards, gradient-orb backgrounds, fake terminal logs, or oversized
  marketing hero.
- Use icons for copy, refresh, verify, history, and external-link actions.
- Use tooltips for unfamiliar icon-only controls.
- Maintain stable dimensions so loading and state changes do not shift layout.

Recommended implementation: Vite, React, and TypeScript in `frontend/`.
Another stack is acceptable if it preserves the same-origin contract and
ships faster.

## 12. Acceptance Criteria

Frontend is complete only when:

- A nontechnical user can understand the product without reading the README.
- The verified existing run renders without calling external providers.
- A fresh explicit request can return `MISS-GENERATED`.
- Repeating the same request returns `HIT`.
- The returned image, headers, receipt, and verification are all real.
- Completed and failed runs appear in history.
- Every required loading, empty, success, and error state exists.
- No secret or provider key reaches the browser bundle.
- No production request defaults to localhost.
- Desktop and mobile screenshots show no overlap or horizontal overflow.
- Playwright verifies the primary flow at desktop and mobile widths.
- Frontend tests and build pass in CI.
- `memory.md` is updated, then the milestone is committed and pushed.

## 13. Boundaries

- Do not deploy without MystiqueMide's explicit approval.
- Do not apply B2 lifecycle deletion rules.
- Do not rename or migrate the existing B2 bucket.
- Do not alter historical run IDs or receipts.
- Do not expose prompts publicly beyond the existing judge-proof requirements
  without confirming the privacy tradeoff.
- Keep commits authored only by MystiqueMide
  `<splashmediahub@gmail.com>`, with no AI co-author metadata.

## 14. Useful Files

| File | Purpose |
|---|---|
| `README.md` | Current project overview and setup |
| `docs/DESIGN.md` | Product interface direction |
| `docs/ARCHITECTURE.md` | Backend architecture and object layout |
| `docs/BACKEND_RUNBOOK.md` | Backend operations |
| `docs/SECURITY.md` | Known limits and accepted risks |
| `rules.json` | Asset key and generation rules |
| `backend/app/main.py` | HTTP routes |
| `backend/app/judge.py` | Existing proof-page implementation |
| `backend/tests/test_origin.py` | API behavior examples |
| `memory.md` | Project decisions and verified checkpoints |

