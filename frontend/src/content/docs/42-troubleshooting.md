---
title: Troubleshooting
slug: troubleshooting
section: Operations
order: 140
purpose: Diagnose configuration, generation, B2, browser, receipt, and deployment failures.
keywords: troubleshoot, diagnose, failure, health, b2, provider
updated: July 29, 2026
---

Start every investigation with the health response and the exact failing route.

## Backend reports unavailable

**Symptoms:** The UI shows backend unavailable, or `/health` does not return.

**Checks:**

```bash
curl -v --max-time 10 http://127.0.0.1:8000/health
docker ps --filter name=qavelys
```

**Fix:** Start the process on port `8000`, check container logs, and confirm the deployment router forwards to that port.

## Health is online but generation is disabled

**Symptoms:** Studio cannot generate.

**Cause:** One or more readiness flags is false.

```bash
curl -fsS http://127.0.0.1:8000/health
```

Configure the missing B2, NVIDIA, Groq, or generation access secret. Do not paste secret values into support messages.

## Access code errors

- `401`: enter or send the code.
- `403`: the entered code does not match.
- `503`: the server requires auth but has no configured token.

After rotating the token, close and reopen the Studio tab or replace its stored code.

## Rate limited

Inspect `Retry-After` and `X-Origin-Rate-Limit-Scope`.

```bash
curl -i -H "Authorization: Bearer ${QAVELYS_ACCESS_CODE}" \
  "https://origin.example/assets/product/new.png"
```

Wait for the provided duration. Reusing an existing B2 key returns a hit without consuming quota.

## B2 request failed

**Symptoms:** `502` on assets, runs, verification, or history.

Check endpoint, region, bucket name, key ID, application key, and bucket capabilities. Confirm the endpoint region matches the bucket.

Run the explicit storage check only in a safe environment. It writes one small `_checks/` object:

```bash
PYTHONPATH=backend .venv/bin/python backend/scripts/check_b2_storage.py
```

## Generation failed

Read the safe receipt path from `X-Origin-Receipt`.

```bash
curl -fsS "https://origin.example/api/runs/<run-id>"
```

Check provider configuration, timeout values, model name, rule dimensions, and candidate format. Raw provider errors are intentionally hidden.

## Verification is false

Inspect each named check in `/api/verify/{run_id}`. A failed final, receipt, source, manifest, or reject hash means the stored bytes no longer match the receipt.

Use B2 object versions to inspect or restore the expected object. Do not rewrite the receipt to hide the mismatch.

## A documentation route opens the wrong page

The in-app portal owns `/docs/*`. FastAPI's interactive OpenAPI explorer is `/api/docs`. Rebuild the frontend after changing documentation:

```bash
cd frontend && npm run build
```

## Browser page is stale

Hard refresh once and check failed network requests. Asset responses use `no-store`, but hashed frontend files can be cached by the edge.
