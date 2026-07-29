---
title: Deploy on Render
slug: render-deployment
section: Operations
order: 146
purpose: Deploy and verify the single-container Qavelys service on Render.
keywords: render, deploy, docker, production, health, free
updated: July 29, 2026
---

# Deploy on Render

Qavelys runs as one free Docker web service. Backblaze B2 remains the durable
state store, so no Render database or disk is required.

## Deployment shape

| Setting | Value |
|---|---|
| Runtime | Root Dockerfile |
| Region | Virginia |
| Plan | Free |
| Instances | One |
| Health check | `GET /health` |
| State | Private Backblaze B2 bucket |
| Public URL | `https://qavelys.onrender.com` |

The repository's `render.yaml` defines the service and its non-secret defaults.

## Security

The deployment secret store holds B2, NVIDIA, and Groq credentials. Render
generates the private Studio access token. Public proof routes remain read-only,
while generation requires the bearer code and stays behind miss-only quotas.

## Verify without generating

```bash
./bin/qavelys health --url https://qavelys.onrender.com
./bin/qavelys flow run read-only-proof \
  --url https://qavelys.onrender.com
./bin/qavelys deploy check \
  --environment production \
  --url https://qavelys.onrender.com
```

## Free-service sleep

Render can put the service to sleep after 15 minutes without inbound traffic.
The first request after sleep can take about one minute. Call `/health` before a
planned use so the service is awake.
