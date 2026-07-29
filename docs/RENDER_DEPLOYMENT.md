# Render Deployment

Qavelys runs on Render as one free Docker web service. Backblaze B2 remains the
durable state store, so the service does not need a Render database or disk.

## Tracked Configuration

`render.yaml` defines:

- The root Dockerfile and build context
- One free instance in Virginia
- `GET /health` as the deployment health check
- Deployment after GitHub checks pass
- Non-secret production defaults
- Secret placeholders for B2, NVIDIA, and Groq
- A Render-generated generation access token

## Secrets

The following values must come from the deployment secret store:

```text
BACKBLAZE_B2_ENDPOINT
BACKBLAZE_B2_REGION
BACKBLAZE_B2_BUCKET
BACKBLAZE_B2_KEY_ID
BACKBLAZE_B2_APPLICATION_KEY
NVIDIA_API_KEY
GROQ_API_KEY
```

Never commit their values. Keep `ORIGIN_REQUIRE_GENERATION_AUTH=true`.

## Deploy

Authenticate and select the workspace:

```bash
render login
render workspace set
render blueprints validate render.yaml
```

The service can be created from the Blueprint in the Render Dashboard or with
the official CLI. Git-backed deployments follow the `main` branch.

## Verify

Use read-only checks before sending a valid generation request:

```bash
./bin/qavelys health --url https://qavelys.onrender.com
./bin/qavelys flow run read-only-proof \
  --url https://qavelys.onrender.com
./bin/qavelys deploy check \
  --environment production \
  --url https://qavelys.onrender.com
./bin/qavelys qa --url https://qavelys.onrender.com
```

These checks verify authentication with missing and invalid codes only. They do
not send the valid token or trigger generation.

## Free-Service Behavior

Render may spin the service down after 15 minutes without inbound traffic. The
first request after sleep can take about one minute while the service wakes.
Warm the free service with `GET /health` before planned use.

The filesystem is ephemeral. This does not affect completed Qavelys runs because
assets, manifests, rejects, sources, and receipts are stored in B2.
