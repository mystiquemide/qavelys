---
title: Protect generation
slug: authentication
section: How-to guides
order: 30
purpose: Configure, send, rotate, and troubleshoot the shared generation access code.
keywords: authentication, bearer, token, access code, rotation, security
updated: July 29, 2026
---

Qavelys uses one shared bearer access code to protect the generation route. Read-only proof routes remain public.

## Configure the access code

Generate a random value:

```bash
openssl rand -hex 32
```

Set both variables in the runtime secret store:

```text
ORIGIN_REQUIRE_GENERATION_AUTH=true
ORIGIN_GENERATION_TOKEN=<generated value>
```

The production container sets `ORIGIN_REQUIRE_GENERATION_AUTH=true` by default. If the token is missing, generation fails closed with `503`.

## Send the code

```bash
curl \
  -H "Authorization: Bearer ${QAVELYS_ACCESS_CODE}" \
  "https://your-origin.example/assets/demo/example.png"
```

The Studio asks for the same code. It stores the value in `sessionStorage`, which limits persistence to the current browser tab. The code is not compiled into the frontend bundle.

## Public and protected routes

| Route | Access |
| --- | --- |
| `/assets/{key}` | Bearer code when auth is required |
| `/api/assets/{key}` | Public, read-only |
| `/api/runs` | Public |
| `/api/runs/{run_id}` | Public |
| `/api/verify/{run_id}` | Public |
| `/judge/{run_id}` | Public |
| `/health` | Public and secret-safe |

## Rotate the code

1. Generate a new value.
2. Replace `ORIGIN_GENERATION_TOKEN` in the deployment secret store.
3. Redeploy or restart the service.
4. Share the new code only with intended reviewers.
5. Confirm the old code returns `403`.

Existing receipts and assets are unaffected.

## Security limits

The shared code is suitable for a controlled demo. It is not user identity, role-based authorization, OAuth, or a billing boundary. Anyone with the code can request generation until quotas stop them.

For a broader public service, put identity-aware authentication and a distributed rate limiter at the edge. Keep B2 and provider credentials only in the backend runtime.

## Error behavior

| Status | Meaning | Action |
| --- | --- | --- |
| `401` | No bearer code | Add the `Authorization` header |
| `403` | Code rejected | Check or rotate the configured value |
| `503` | Auth required but server token missing | Configure the runtime secret |

Responses never include the configured token.
