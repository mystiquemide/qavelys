---
title: Operate and deploy
slug: operations
section: Operations
order: 130
purpose: Build, monitor, back up, recover, and deploy the single-container Qavelys service.
keywords: operations, deploy, docker, cloudflare, health, backup, logging
updated: July 29, 2026
---

Qavelys runs as one non-root Docker container and uses B2 for durable state.

## Build and run

```bash
docker build -t qavelys .
docker run --rm --env-file .env.local \
  -p 127.0.0.1:8000:8000 \
  qavelys
```

The image health check calls `/health`. The process uses `PORT` when the
platform provides it and defaults to `8000` locally.

## Render deployment shape

The active free production path is one Render Docker web service. B2 remains
the state store, so no database or disk is needed. See
[Deploy on Render](/docs/render-deployment).

## Railway deployment shape

The prepared Railway path is one Docker service with a Railway HTTPS domain.
It currently requires a paid Railway account. See
[Deploy on Railway](/docs/railway-deployment).

## Cloudflare deployment shape

The prepared Cloudflare shape is:

1. A Worker receives public traffic.
2. A named Cloudflare Container runs the existing Docker image.
3. The Worker forwards requests to container port `8000`.
4. Container secrets provide B2, Groq, NVIDIA, and generation credentials.

Cloudflare Containers require the Workers Paid plan. Do not claim or attempt a container deployment on a free-only account.

## Health checks

```bash
curl -fsS https://origin.example/health
```

Check the response body, not only HTTP `200`. Required production flags are:

- `b2.configured: true`
- `genblaze.configured: true`
- `groq.configured: true`
- `origin.generation_auth_required: true`
- `origin.generation_auth_configured: true`

## Logging

Runtime logs contain cache hits, generation starts, completions, failures, and throttling. They omit prompts, provider errors, and secret values.

Useful alert classes:

- repeated `origin_generation_throttled`
- rising B2 `502` responses
- provider-backed generation failures
- health configuration flags changing to false

Tracing and custom metrics are not currently implemented.

## Backups and recovery

B2 is the durable record. Keep bucket versioning enabled. Recovery consists of restoring or selecting a previous object version through Backblaze, then rerunning `/api/verify/{run_id}`.

The container filesystem is disposable. Do not store required state there.

## Scaling

The current service intentionally uses one process because locks and quotas are local memory. Multiple instances can exceed global budgets or duplicate generation unless a shared coordination and rate-limit store is added.

## CI

Backend CI runs tests, Bandit, secret scanning, dependency checks, dependency audit, and a container build. Frontend CI runs lint, dependency audit, TypeScript build, and deterministic desktop/mobile Playwright tests.

## Incident response

1. Disable generation by removing the token or setting an unreachable private route.
2. Rotate leaked provider, B2, and generation credentials.
3. Review safe application and Cloudflare logs.
4. Verify affected receipt and asset hashes.
5. Restore B2 object versions if required.
6. Record the incident and exact remediation in the private operations log.
