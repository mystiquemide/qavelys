# Railway Deployment

Qavelys runs on Railway as one Docker service. Backblaze B2 remains the durable
state store, so the deployment does not need a Railway database or volume.

## Runtime

- Builder: root `Dockerfile`
- Process: one Uvicorn worker
- Port: Railway-provided `PORT`
- Health check: `GET /health`
- Restart policy: on failure, up to three retries
- Public networking: Railway HTTPS domain

The root `railway.json` keeps these settings in source control.

## Required Variables

Configure these as Railway service variables:

```text
BACKBLAZE_B2_ENDPOINT
BACKBLAZE_B2_REGION
BACKBLAZE_B2_BUCKET
BACKBLAZE_B2_KEY_ID
BACKBLAZE_B2_APPLICATION_KEY
ORIGIN_PUBLIC_BASE_URL
ORIGIN_GENERATION_TOKEN
NVIDIA_API_KEY
GROQ_API_KEY
```

Keep `ORIGIN_REQUIRE_GENERATION_AUTH=true`. Do not set
`ORIGIN_TRUSTED_CLIENT_IP_HEADER` unless a trusted proxy removes caller values
and writes its own client IP header.

The remaining non-secret defaults are documented in `.env.example`.

## Deploy

The repository must be linked to its own Railway project, not another service:

```bash
railway status
railway up --service qavelys --environment production
railway domain --service qavelys
```

After the domain exists, set `ORIGIN_PUBLIC_BASE_URL` to its HTTPS URL and
redeploy.

## Verify

Use only read-only checks until generation credentials and limits are confirmed:

```bash
./bin/qavelys health --url https://your-service.up.railway.app
./bin/qavelys flow run read-only-proof --url https://your-service.up.railway.app
./bin/qavelys deploy check \
  --environment production \
  --url https://your-service.up.railway.app
./bin/qavelys qa --url https://your-service.up.railway.app
```

The generation authentication check sends only missing and deliberately invalid
access codes. It never sends a valid generation request.

## Cost Controls

Deploy one replica and do not add a database or volume. Qavelys already limits
new B2 misses to 10 per minute, 3 per client per hour, and 25 per day. Existing
B2 hits do not consume provider quota.

Railway compute usage is separate from provider quota. Check workspace usage and
configure a billing limit in Railway before leaving the service running beyond
the required service window.

## Rollback

Use the Railway deployment history to redeploy a previous successful image.
Backblaze objects and receipts do not roll back with application code. They are
durable evidence and must not be deleted during a service rollback.
