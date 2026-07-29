# Qavelys QA

## Fast Release Check

With Qavelys running:

```bash
./bin/qavelys qa
```

This validates configuration, health, auth posture, OpenAPI, the B2 seed asset,
its receipt, and every integrity check.

## Full Release Check

```bash
./bin/qavelys qa full --timeout 300
```

The full command adds dependency consistency, security lint, TypeScript checks,
backend tests, desktop and mobile Playwright tests, frontend and Cloudflare
builds, the production Docker image, response headers, static routes, and
deployment-style read-only checks.

## Production Deployment Check

```bash
./bin/qavelys deploy check \
  --environment production \
  --url https://qavelys.example
```

Production mode requires the stronger edge header set and treats incomplete
public generation protection as a release issue.

## CI

```bash
./bin/qavelys config check --ci --json
```

CI without provider secrets reports missing live integrations as warnings. Live
proof checks belong in a protected deployment job with an explicit URL.
