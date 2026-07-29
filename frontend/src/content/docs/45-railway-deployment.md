---
title: Deploy on Railway
slug: railway-deployment
section: Operations
order: 145
purpose: Deploy and verify the single-container Qavelys service on Railway.
keywords: railway, deploy, docker, production, health, cost
updated: July 29, 2026
---

# Deploy on Railway

Qavelys runs as one Docker service on Railway. Backblaze B2 remains the durable
state store, so no Railway database or volume is required.

## Deployment shape

| Setting | Value |
|---|---|
| Builder | Root `Dockerfile` |
| Runtime | One Uvicorn process |
| Port | Railway-provided `PORT` |
| Health check | `GET /health` |
| State | Private Backblaze B2 bucket |
| Public access | Railway HTTPS domain |

The repository's `railway.json` defines the health check and restart policy.

## Required secrets

Set the B2 application credentials, `NVIDIA_API_KEY`, `GROQ_API_KEY`, and a
private `ORIGIN_GENERATION_TOKEN` in Railway. Keep
`ORIGIN_REQUIRE_GENERATION_AUTH=true`.

Set `ORIGIN_PUBLIC_BASE_URL` to the final Railway HTTPS domain so run reports
produce correct public links.

## Verify without spending generation quota

```bash
./bin/qavelys health --url https://your-service.up.railway.app
./bin/qavelys flow run read-only-proof \
  --url https://your-service.up.railway.app
./bin/qavelys deploy check \
  --environment production \
  --url https://your-service.up.railway.app
```

These checks read the verified seed asset and test generation authentication
with missing or invalid codes. They do not send a valid generation request.

## Cost boundary

Use one replica. Do not add a Railway database or volume. Railway compute usage
is separate from provider quota, so review workspace usage before leaving the
service running after the demo.
