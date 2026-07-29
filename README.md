# Generative S3 Origin

A B2-backed generative media origin for the Backblaze Generative Media
Hackathon. A request first checks Backblaze B2. Missing assets are refined with
Groq, generated as multiple candidates through Genblaze and NVIDIA NIM,
quality-gated, promoted to a durable B2 key, and linked to hash-verifiable
receipts. Repeated requests are ordinary B2 hits.

Frontend work is intentionally paused. The backend and its existing
server-rendered judge proof route are the current source of truth.

## Backend Flow

```text
GET /assets/{key}
  -> validate key and check B2 final/{key}
  -> return HIT when present
  -> match rules.json on miss
  -> refine prompt with Groq, with fallback
  -> generate two candidates through Genblaze + NVIDIA
  -> reject unsafe or lower-ranked candidates
  -> store sources, candidates, manifest, final asset, and receipt in B2
  -> return MISS-GENERATED
```

## Start

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
cp .env.example .env.local
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

The required values are documented in `.env.example`. Never commit
`.env.local`.

The backend also has a production-shaped container:

```bash
docker build -t generative-s3-origin .
docker run --rm --env-file .env.local -p 127.0.0.1:8000:8000 generative-s3-origin
```

```bash
curl -i http://localhost:8000/assets/demo/lifestyle.png
curl -i http://localhost:8000/assets/demo/lifestyle.png
curl -s http://localhost:8000/api/runs?limit=5
```

The first asset request invokes external providers if the key is absent. Use an
existing run with the integrity script when you need a no-cost verification.

```bash
.venv/bin/python backend/scripts/check_run_integrity.py RUN_ID
```

## Test

```bash
.venv/bin/python -m pytest -q
.venv/bin/bandit -r backend/app backend/scripts -q
.venv/bin/python -m pip check
```

See `docs/BACKEND_RUNBOOK.md` for API, B2 layout, operational limits, and live
checks. See `docs/SECURITY.md` for the current audit and accepted dependency
constraint. Architecture and judging strategy are in `docs/ARCHITECTURE.md` and
`docs/WIN_PLAN.md`.
