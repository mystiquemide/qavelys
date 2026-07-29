# Qavelys QA Troubleshooting

## Health Fails

Start the production image or pass the correct URL:

```bash
./bin/qavelys health --url http://127.0.0.1:8000
```

## Authentication Is a Warning

The service is failing closed because no generation access code is configured.
Set `ORIGIN_GENERATION_TOKEN` in the deployment secret store. Do not commit it.

## Read-Only Proof Fails

Check B2 credentials, the fixed seed object, receipt, and manifest. Run:

```bash
./bin/qavelys flow run read-only-proof --timeout 180
```

Review `artifacts/qa/summary.json` for the exact failed stage.

## Browser Tests Time Out

Confirm Chromium is installed:

```bash
cd frontend
npx playwright install chromium
```

Then rerun `npm run test:e2e` directly.

## Cloudflare Build Fails

Run the dry-run from `cloudflare`:

```bash
npm run check
```

Cloudflare Containers require the Workers Paid plan for real deployment. The
dry-run does not deploy or change billing.
