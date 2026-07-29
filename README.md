# Qavelys

Generate missing media once, verify it, and serve it from Backblaze B2.

[![Backend CI](https://github.com/mystiquemide/qavelys/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/mystiquemide/qavelys/actions/workflows/backend-ci.yml)
[![Frontend CI](https://github.com/mystiquemide/qavelys/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/mystiquemide/qavelys/actions/workflows/frontend-ci.yml)
[![Cloudflare CI](https://github.com/mystiquemide/qavelys/actions/workflows/cloudflare-ci.yml/badge.svg)](https://github.com/mystiquemide/qavelys/actions/workflows/cloudflare-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-111111.svg)](LICENSE)

[Open Qavelys](https://qavelys.onrender.com) ·
[Read the documentation](https://qavelys.onrender.com/docs) ·
[Inspect a verified run](https://qavelys.onrender.com/runs/9f7a1fb0-03c5-4e37-9976-125545cc83a4)

![Qavelys landing page](docs/screenshots/landing-desktop.png)

Qavelys is a generative media origin for applications that address assets by
key. It checks B2 first. A missing object triggers authenticated prompt
refinement, Genblaze candidate generation, deterministic validation, winner
promotion, and durable evidence writes. Repeated requests return the stored B2
object without spending generation quota.

## Core Features

- B2-first object lookup with `MISS-GENERATED` and `HIT` response evidence
- Rules-driven generation for predictable asset key patterns
- Groq prompt refinement and NVIDIA image generation through Genblaze
- Deterministic format, dimensions, and size validation
- Final, reject, source, manifest, and receipt objects stored in B2
- SHA-256 verification across receipts and stored artifacts
- Fail-closed generation access with client and global quotas
- Public read-only asset, receipt, history, and verification routes
- Responsive Origin Studio and searchable in-app documentation

## Product Screens

### Origin Studio

![Qavelys Origin Studio showing a B2 cache hit](docs/screenshots/studio-cache-hit-desktop.png)

### Verified Receipt

![Qavelys receipt verification](docs/screenshots/receipt-desktop.png)

Mobile captures are available in [`docs/screenshots`](docs/screenshots).

## Architecture

```mermaid
flowchart LR
    A[Asset request] --> B{Final object in B2?}
    B -->|HIT| C[Serve stored media]
    B -->|MISS| D[Authenticate and apply quotas]
    D --> E[Match rules.json]
    E --> F[Refine prompt with Groq]
    F --> G[Generate candidates through Genblaze]
    G --> H[Validate and select]
    H --> I[Write sources, reject, manifest, final, receipt]
    I --> J[Verify hashes]
    J --> C
```

Backblaze B2 is the system of record. Qavelys does not need an application
database for completed runs because canonical receipts and their related
objects remain in B2.

See [Architecture](docs/ARCHITECTURE.md) for object layout, trust boundaries,
receipts, and request sequencing.

## Quick Start

Prerequisites:

- Python 3.12
- Node.js 22
- Backblaze B2 S3-compatible credentials
- NVIDIA NIM and Groq API keys

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
cp .env.example .env.local

.venv/bin/python -m uvicorn app.main:app \
  --app-dir backend \
  --host 127.0.0.1 \
  --port 8000
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`.

## Environment

| Variable | Required | Purpose |
|---|---:|---|
| `BACKBLAZE_B2_ENDPOINT` | Yes | B2 S3-compatible endpoint |
| `BACKBLAZE_B2_KEY_ID` | Yes | Server-side B2 application key ID |
| `BACKBLAZE_B2_APPLICATION_KEY` | Yes | Server-side B2 application key |
| `BACKBLAZE_B2_BUCKET` | Yes | Private B2 bucket |
| `NVIDIA_API_KEY` | Yes | Image generation provider access |
| `GROQ_API_KEY` | Yes | Prompt refinement |
| `ORIGIN_REQUIRE_GENERATION_AUTH` | Production | Enables fail-closed generation auth |
| `ORIGIN_GENERATION_TOKEN` | Production | Bearer access code for generation misses |

All supported settings and safe defaults are documented in
[`.env.example`](.env.example) and the
[configuration reference](https://qavelys.onrender.com/docs/configuration).
Never commit `.env.local`.

## API

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | Minimal readiness response |
| `GET` | `/assets/{key}` | Return a B2 hit or generate an authenticated miss |
| `GET` | `/api/assets/{key}` | Read stored media without generation |
| `GET` | `/api/runs?limit=20` | List recent receipt summaries |
| `GET` | `/api/runs/{run_id}` | Return a canonical receipt |
| `GET` | `/api/verify/{run_id}` | Recompute artifact integrity |
| `GET` | `/reports/{run_id}` | Render a human-readable run report |
| `GET` | `/api/docs` | OpenAPI explorer |

## Verification

```bash
# Backend and CLI tests
PYTHONPATH=backend PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  .venv/bin/python -m pytest -q

# Frontend checks
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend run test:e2e

# Cloudflare Worker checks
npm --prefix cloudflare run check

# Full release QA
./bin/qavelys qa full --timeout 300
```

The controlled production run documented in
[Production Validation](docs/PRODUCTION_VALIDATION.md) passed all nine receipt
and artifact integrity checks, followed by a byte-identical B2 hit.

## Deployment

The active service runs as a Docker web service on Render. Cloudflare Container
and Railway configurations are also maintained.

See [Deployment](docs/DEPLOYMENT.md) for prerequisites, environment variables,
platform guides, and post-deploy checks.

## Repository Layout

```text
.
├── backend/          FastAPI service, providers, storage, and tests
├── frontend/         React, TypeScript, Vite, and Playwright
├── cloudflare/       Worker routing and Container integration
├── qavelys_cli/      Release and production QA commands
├── docs/             Architecture, operations, security, and deployment
├── ops/              Reviewed infrastructure policy proposals
├── rules.json        Asset-key generation rules
└── render.yaml       Active Render service configuration
```

## Security

Generation credentials stay server-side. Production generation fails closed
without a configured bearer code, and quotas apply only to new B2 misses.
Public receipts can contain prompt provenance, so confidential prompts must not
be sent to a public deployment.

Read [SECURITY.md](SECURITY.md) before reporting a vulnerability or exposing a
deployment.

## Limits

Qavelys is an HTTP origin, not a complete signed S3 proxy. Quality checks are
deterministic media checks rather than subjective image scoring. Rate counters
and active-key locks are process-local, so multiple workers require shared
coordination.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, verification, and pull request
guidance.

## License

Qavelys is licensed under the [MIT License](LICENSE).
