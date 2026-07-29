# Cloudflare Deployment

Qavelys uses a Cloudflare Worker for static assets, security headers, edge
generation authentication, and request routing. API routes are forwarded to
one named Cloudflare Container running `Dockerfile.cloudflare`.

Cloudflare Containers require the Workers Paid plan. The deployment must not
continue on a free-only account without the account owner approving the plan
and its charges.

## Architecture

```mermaid
flowchart LR
  Browser --> Worker
  Worker -->|Static and SPA routes| Assets[Workers Static Assets]
  Worker -->|API and report routes| Container[Qavelys Container]
  Container --> B2[Backblaze B2]
  Container --> Groq
  Container --> NVIDIA[NVIDIA NIM]
```

The Worker validates the bearer code before `/assets/*` can start a container.
It also removes any caller-provided `X-Qavelys-Client-IP` value and replaces it
with Cloudflare's connecting address. The backend trusts that header only in
the Cloudflare image.

## Local validation

```bash
cd cloudflare
npm install
npm run check
```

The check typechecks the Worker and runs a Wrangler dry-run. It does not deploy.

## Required secrets

Set these with Wrangler. Do not place values in `wrangler.jsonc`.

```bash
cd cloudflare
npx wrangler secret put BACKBLAZE_B2_KEY_ID --config ../wrangler.jsonc
npx wrangler secret put BACKBLAZE_B2_APPLICATION_KEY --config ../wrangler.jsonc
npx wrangler secret put NVIDIA_API_KEY --config ../wrangler.jsonc
npx wrangler secret put GROQ_API_KEY --config ../wrangler.jsonc
npx wrangler secret put ORIGIN_GENERATION_TOKEN --config ../wrangler.jsonc
```

The deploy command refuses to proceed if required secrets are absent.

## Deploy

```bash
cd cloudflare
npm run deploy
npm run status
```

The first container deployment can take several minutes to provision. Requests
may return `503` with `Retry-After: 5` during startup.

## Verify

```bash
export QAVELYS_URL=https://qavelys.<subdomain>.workers.dev
curl -fsS "$QAVELYS_URL/health"
curl -fsS "$QAVELYS_URL/"
curl -fsS "$QAVELYS_URL/docs"
curl -fsS "$QAVELYS_URL/api/runs?limit=1"
curl -i "$QAVELYS_URL/assets/product/unauthorized.png"
```

The unauthorized generation request must return `401` without reaching the
container generation path. Then run the read-only deployment check from the QA
CLI. Do not create a new generation during deployment verification unless the
provider cost is explicitly approved.

## Rollback

Use the Cloudflare Workers deployment history to roll back the Worker and
container image. B2 state is independent of the deployment. Verify the selected
version's `/health`, static assets, receipt route, and existing B2 hit before
restoring public traffic.
