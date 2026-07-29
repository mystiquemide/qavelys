# Qavelys QA CLI Architecture

## Inspected Application

| Area | Repository evidence |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn under `backend/app` |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS 4 under `frontend` |
| Storage | Private Backblaze B2 bucket through its S3-compatible API |
| Generation | Genblaze with NVIDIA NIM image generation |
| Prompt refinement | Groq |
| Edge deployment | Cloudflare Worker, Static Assets, Durable Object, Container |
| Package managers | `pip` and `npm` |
| Browser tests | Playwright, desktop and mobile Chromium projects |
| Backend tests | Pytest |
| CI | Separate backend, frontend, and Cloudflare GitHub Actions workflows |
| State | B2 objects and receipts, no application database |
| Authentication | Bearer access code on generation only |
| Rate limits | Process-local miss-only quotas |
| Logs | Uvicorn and structured origin events |

## Entry Points

- Backend: `uvicorn app.main:app --app-dir backend`
- Production image: root `Dockerfile`
- Cloudflare container: `Dockerfile.cloudflare`
- Frontend: `frontend/src/main.tsx`
- Worker: `cloudflare/src/index.ts`
- Browser tests: `frontend/e2e`

## Real API Routes

| Route | Safety |
|---|---|
| `GET /health` | Read-only |
| `GET /api/assets/{key}` | Read-only B2 fetch, never generates |
| `GET /api/runs` | Read-only |
| `GET /api/runs/{run_id}` | Read-only |
| `GET /api/verify/{run_id}` | Read-only integrity recomputation |
| `GET /reports/{run_id}` | Read-only HTML report |
| `GET /assets/{key}` | May generate and spend provider quota on a B2 miss |

The CLI must not call `/assets/{key}` by default. The verified proof flow uses
the fixed seed key and only `/api/*` routes.

## Critical Product Flow

`read-only-proof`:

1. Read `/health` and validate its schema.
2. Fetch the verified seed through `/api/assets/{key}`.
3. Require `X-Origin-Cache: HIT` and `X-Origin-Read-Only: true`.
4. Read the matching receipt.
5. Recompute integrity through `/api/verify/{run_id}`.
6. Require every returned check to pass.
7. Cross-check the run ID and asset key between responses.

## Configuration

Required live integration values:

- `BACKBLAZE_B2_ENDPOINT`
- `BACKBLAZE_B2_REGION`
- `BACKBLAZE_B2_BUCKET`
- `BACKBLAZE_B2_KEY_ID`
- `BACKBLAZE_B2_APPLICATION_KEY`
- `NVIDIA_API_KEY`
- `GROQ_API_KEY`

Required for public generation:

- `ORIGIN_REQUIRE_GENERATION_AUTH=true`
- `ORIGIN_GENERATION_TOKEN`

The CLI reads `.env.local` without printing values. Secret fields are represented
only as present, missing, or invalid.

## Supported Commands

- `health`
- `doctor`
- `config check`
- `auth check`
- `api check`
- `flow list`
- `flow run read-only-proof`
- `lint`
- `typecheck`
- `build`
- `test backend|frontend|e2e|all`
- `qa`
- `qa full`
- `deploy check`
- `diagnose`
- `report`

No database, cache, queue, migration, seed, signup, login, logout, or destructive
storage commands are exposed because those systems and flows do not exist.

## Safety Boundaries

- All service checks default to read-only routes.
- Provider-spending generation is not part of `qa`, `qa full`, or deployment
  verification.
- No B2 objects are created, changed, hidden, or deleted.
- No service is killed or restarted.
- Secrets are never included in terminal or artifact output.
- Timeouts are bounded and failures return non-zero exit codes.
- Production checks require an explicit URL and remain read-only.

## Artifact Contract

Every substantive command writes:

- `artifacts/qa/summary.json`
- `artifacts/qa/summary.md`
- `artifacts/qa/junit.xml`

The JSON schema contains command, status, timing, environment, summary counts,
structured checks, and artifact paths. Check statuses are `pass`, `fail`,
`warn`, and `skip`.
