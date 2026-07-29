# Deployment

## Production Shape

Qavelys runs as one Docker web service. The image builds the React frontend,
installs the FastAPI backend, runs as an unprivileged user, and serves both
from one origin. Backblaze B2 stores durable media and run evidence, so the
service needs no database or attached disk.

The active deployment is:

- Service: [qavelys.onrender.com](https://qavelys.onrender.com)
- Platform: Render
- Health check: `/health`
- Configuration: `render.yaml`

## Required Secrets

| Variable | Purpose |
|---|---|
| `BACKBLAZE_B2_KEY_ID` | B2 application key ID |
| `BACKBLAZE_B2_APPLICATION_KEY` | B2 application key |
| `NVIDIA_API_KEY` | Image generation |
| `GROQ_API_KEY` | Prompt refinement |
| `ORIGIN_GENERATION_TOKEN` | Production generation bearer code |

Non-secret settings are documented in `.env.example` and may be stored in the
platform configuration.

## Local Production Build

```bash
docker build --tag qavelys:local .
docker run --rm \
  --env-file .env.local \
  --publish 127.0.0.1:8000:8000 \
  qavelys:local
```

Verify:

```bash
curl -fsS http://127.0.0.1:8000/health
./bin/qavelys qa full --url http://127.0.0.1:8000 --timeout 300
```

## Platform Guides

- [Render](RENDER_DEPLOYMENT.md)
- [Cloudflare Worker and Container](CLOUDFLARE_DEPLOYMENT.md)
- [Railway](RAILWAY_DEPLOYMENT.md)

Cloudflare Containers require a paid Workers plan. Railway account and plan
requirements must be reviewed before creating a service.

## Post-Deploy Verification

Run read-only checks first:

```bash
curl -fsS https://your-origin.example/health
./bin/qavelys flow run read-only-proof \
  --url https://your-origin.example
./bin/qavelys deployment check \
  --url https://your-origin.example \
  --environment production
```

Confirm:

- `/health`, `/`, `/studio`, `/docs`, and `/api/docs` return successfully
- security headers are present
- missing and invalid generation codes are rejected
- the known B2 proof asset returns through `/api/assets/{key}`
- the known receipt passes `/api/verify/{run_id}`

An authenticated generation miss spends provider quota and should be run only
as a controlled release check.

## Rollback

Roll back the application image or deployment commit through the hosting
platform. B2 objects and receipts are durable state and are not rolled back
with application code.
