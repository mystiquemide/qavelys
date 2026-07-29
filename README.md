# Qavelys

**Generate once. Serve from B2.**

A B2-backed generative media origin. A request first checks Backblaze B2.
Missing assets are refined with Groq, generated as candidates through Genblaze
and NVIDIA NIM, quality-gated, promoted to a durable B2 key, and linked to
hash-verifiable receipts. Repeated requests are ordinary B2 hits.

## Product UI

| Route | Purpose |
|---|---|
| `/` | Landing: thesis, pipeline, verified proof |
| `/studio` | Origin studio: generate, cache check, evidence, history |
| `/runs/{run_id}` | Live receipt + integrity checks |
| `/judge/{run_id}` | Server-rendered full run report (API path name unchanged) |
| `/docs` | Searchable in-app developer documentation |
| `/api/docs` | FastAPI OpenAPI explorer |

## Quick start

### Backend

```bash
python -m venv .venv
# Windows
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
# Unix
.venv/bin/python -m pip install -r backend/requirements-dev.txt

cp .env.example .env.local
# fill Backblaze, NVIDIA, Groq values
# generate ORIGIN_GENERATION_TOKEN with: openssl rand -hex 32

# Windows
.\.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
# Unix
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. The Vite dev server proxies `/health`, `/assets`,
`/api`, `/judge`, and `/openapi.json` to the backend.

## Demo path (judges / reviewers)

1. Open the landing and confirm the verified seed image loads from B2.
2. Open **Origin studio** (preloads the verified seed without spending providers).
3. Mint a **new** unique key (do not reuse a known HIT key if you want a miss).
4. Press **Generate asset** (may take several seconds).
5. Press **Check B2 cache** and confirm **HIT**.
6. Open **receipt** and integrity checks, or **run report**.

Verified seed (no generation cost when already in B2):

- Asset: `demo/curl-e2e-fixed-20260729112509.png`
- Run: `3a6e355e-84ee-4049-9a51-96962a5b11b7`

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Secret-safe readiness |
| GET | `/assets/{key}` | B2 hit or generate on miss |
| GET | `/api/assets/{key}` | Read stored B2 asset only, never generate |
| GET | `/api/runs?limit=20` | Recent runs |
| GET | `/api/runs/{run_id}` | Receipt JSON |
| GET | `/api/verify/{run_id}` | Integrity recompute |
| GET | `/judge/{run_id}` | Human-readable report HTML |

Allowed key prefixes: `product/`, `demo/`, `social/` (see `rules.json`).
Only the explicit **Generate asset** action uses `/assets/{key}`. Landing,
receipt, history, and cache-check views use the read-only `/api/assets/{key}`
route, so opening proof UI cannot spend provider quota.

Production generation requires the bearer access code from
`ORIGIN_GENERATION_TOKEN`. The Studio keeps an entered code only in the current
tab's session storage. Default miss-only limits are 3 generations per client
per hour, 10 globally per minute, and 25 globally per day. Existing B2 hits do
not consume generation quota.

## Screenshots

| | |
|---|---|
| Landing | ![Landing desktop](docs/screenshots/landing-desktop.png) |
| Studio (B2 HIT) | ![Studio seed](docs/screenshots/studio-seed-desktop.png) |
| Receipt | ![Receipt](docs/screenshots/receipt-desktop.png) |

More: `docs/screenshots/` · dry-run notes: `docs/DRY_RUN_REPORT.md`.

## Tests

Install **dev** backend deps first (includes pytest):

```bash
# backend
.\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python -m pytest -q

# frontend build
cd frontend && npm run build

# e2e smoke (requires backend :8000 + frontend :5173)
cd frontend && npm run test:e2e
```

## Production QA CLI

Run safe health, configuration, API, proof-flow, build, and deployment checks
from one terminal interface:

```bash
./bin/qavelys health
./bin/qavelys flow run read-only-proof
./bin/qavelys qa
./bin/qavelys qa full --timeout 300
```

The CLI defaults to read-only routes and writes JSON, Markdown, and JUnit
evidence under `artifacts/qa/`. See `docs/cli.md`, `docs/qa.md`, and
`docs/troubleshooting.md`.

## Checkpoints

Every completed checkpoint must update `memory.md`, commit, and push. Use the
tracked checkpoint command so those actions happen together:

```bash
python scripts/checkpoint.py \
  "Documentation portal checkpoint completed and verified." \
  --commit "docs: add in-app documentation portal"
```

Validate an entry without changing the repository:

```bash
python scripts/checkpoint.py \
  "Dry-run checkpoint validation." \
  --commit "chore: validate checkpoint tooling" \
  --dry-run
```


## Docs

| File | Content |
|---|---|
| `docs/FRONTEND_HANDOFF.md` | Frontend contracts |
| `docs/FRONTEND_PLAN.md` | UI plan |
| `docs/SR71_LANDING.md` | Landing section gates |
| `docs/ARCHITECTURE.md` | System design |
| `docs/BACKEND_RUNBOOK.md` | Operations |
| `docs/SECURITY.md` | Limits and risks |
| `docs/HALLMARK_AUDIT.md` | Design audit |
| `docs/WEBSITE_UX_AUDIT.md` | UX / submission audit |
| `/docs` | In-app Diátaxis portal |
| `docs/DOCS_INFORMATION_ARCHITECTURE.md` | Portal taxonomy and evidence map |
| `docs/CLOUDFLARE_DEPLOYMENT.md` | Worker and Container deployment runbook |
| `docs/RAILWAY_DEPLOYMENT.md` | Railway Docker deployment runbook |
| `docs/RENDER_DEPLOYMENT.md` | Render free Docker deployment runbook |
| `docs/cli.md` | QA CLI command reference |
| `docs/qa.md` | Standard, full, and production QA |
| `docs/troubleshooting.md` | CLI and deployment troubleshooting |

## Honest limits

Not claimed: full S3 protocol, signed proxy, multi-provider fallback, AI visual
scoring, or cryptographically signed receipts. Validation is format, dimensions,
size, and related deterministic checks.

Do not deploy without explicit approval. Never commit `.env.local`.
