# Backend Runbook

## Local Setup

From the repository root:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
cp .env.example .env.local
```

Fill `.env.local` with the private Backblaze B2, NVIDIA, and Groq values.
The file is ignored by Git. Keep the B2 bucket private.

Generate a private Studio access code with `openssl rand -hex 32`, then set it
as `ORIGIN_GENERATION_TOKEN` in `.env.local`. Keep
`ORIGIN_REQUIRE_GENERATION_AUTH=true` for any public service. The production
container enforces this and returns `503` instead of generating when no token
is configured.

Start the API:

```bash
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Check configuration without exposing secret values:

```bash
curl -fsS http://localhost:8000/health
```

Build and run the backend container:

```bash
docker build -t qavelys .
docker run --rm --env-file .env.local -p 127.0.0.1:8000:8000 qavelys
```

For the active free production path, see `docs/RENDER_DEPLOYMENT.md`. The
container uses the platform's `PORT` variable when present and defaults to
`8000` locally. `docs/RAILWAY_DEPLOYMENT.md` remains as an alternative paid
deployment path.

The image builds the frontend in a Node stage, copies only `frontend/dist`,
and serves it from the same FastAPI origin. It runs as an unprivileged user
and does not contain `.env.local`, tests, docs, scripts, source frontend files,
or frontend development dependencies.

## Verification

Run the local backend suite:

```bash
.venv/bin/python -m pytest -q
.venv/bin/bandit -r backend/app backend/scripts -q
.venv/bin/python -m pip check
```

Verify an existing run without starting a new generation:

```bash
.venv/bin/python backend/scripts/check_run_integrity.py RUN_ID
```

Add `--base-url https://origin.example.com` for a remote service, or
`--skip-asset` to verify receipt artifacts without downloading the final image.

The full live check below creates two NVIDIA candidates and may consume provider
quota:

```bash
PYTHONPATH=backend .venv/bin/python backend/scripts/check_origin_endpoint.py
```

The B2 adapter check writes one small object under `_checks/storage/`:

```bash
PYTHONPATH=backend .venv/bin/python backend/scripts/check_b2_storage.py
```

## API

| Route | Result |
|---|---|
| `GET /health` | Secret-safe configuration status |
| `GET /assets/{key}` | B2 hit or generated-and-promoted media |
| `GET /api/assets/{key}` | Read final B2 media only; return 404 without generation |
| `GET /api/runs?limit=20` | Recent success and failure receipt summaries |
| `GET /api/runs/{run_id}` | Canonical receipt body |
| `GET /api/verify/{run_id}` | Recomputed receipt and artifact checks |
| `GET /reports/{run_id}` | Server-rendered run report |
| `GET /api/docs` | FastAPI OpenAPI explorer |
| `GET /openapi.json` | Machine-readable API schema |

First-time generation returns `X-Origin-Cache: MISS-GENERATED`. Every later
request for that key returns `X-Origin-Cache: HIT` from the durable B2 object.
Generation failures return a safe run ID and receipt URL in response headers.
Use `/api/assets/{key}` for proof pages, previews, and cache inspection. It
returns `X-Origin-Read-Only: true` on a hit and never invokes Groq, Genblaze,
or NVIDIA when the object is absent.

`GET /assets/{key}` accepts `Authorization: Bearer ACCESS_CODE`. Missing and
incorrect codes return `401` and `403` before storage or provider work begins.
Only B2 misses count toward these limits:

| Limit | Default | Environment variable |
|---|---:|---|
| Global burst | 10/minute | `ORIGIN_MAX_GENERATIONS_PER_MINUTE` |
| Per client | 3/hour | `ORIGIN_MAX_GENERATIONS_PER_CLIENT_PER_HOUR` |
| Global budget | 25/day | `ORIGIN_MAX_GENERATIONS_PER_DAY` |

Rate-limit responses include `Retry-After` and
`X-Origin-Rate-Limit-Scope`. Counters are process-local and reset on restart.
Keep one application worker for the current deployment and add a trusted edge rate limiter
before broader public use.

When a trusted proxy supplies client identity, set
`ORIGIN_TRUSTED_CLIENT_IP_HEADER` to the header that the proxy removes and
overwrites. The Cloudflare Worker uses `X-Qavelys-Client-IP`. Never enable this
setting behind a proxy that passes caller-provided values unchanged.

## B2 Data Layout

| Prefix | Retention role |
|---|---|
| `final/` | Durable promoted assets |
| `genblaze/` | Native Genblaze manifests and generated candidates |
| `sources/` | Original input and matched rule snapshots |
| `rejects/` | Non-winning candidate evidence |
| `receipts/` | Canonical success, failure, and by-key records |
| `_checks/` | Explicit live storage-check fixtures |

No lifecycle rule is applied automatically. The proposed reject-only rule is
stored at `ops/proposed-reject-lifecycle.json`. It hides current reject objects
after seven days and permanently deletes them one day later. Review it in the
Backblaze console before applying it. See the
[Backblaze lifecycle rule documentation](https://www.backblaze.com/docs/en/cloud-storage-lifecycle-rules)
for the exact hide and delete behavior.

## Operational Limits

- Run the service from the repository root unless `ORIGIN_RULES_PATH` is an
  absolute path.
- The generation rate limiter and per-key locks are process-local. Use one
  worker until distributed coordination is configured.
- Rotate the production generation token if it is shared beyond intended
  reviewers.
- The API has no user authentication. Restrict network access or add an
  authentication gateway before accepting untrusted public traffic.
- Public run receipts include prompt provenance. Do not send
  confidential prompts to a public deployment.
- B2 is the state store. Restarting the API does not lose completed runs.
- A request that already has a final B2 object does not call Groq or NVIDIA.
- Runtime logs emit cache hits, generation starts, completions, failures, and
  throttling without provider keys, prompts, or provider error messages.
