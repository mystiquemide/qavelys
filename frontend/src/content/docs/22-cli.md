---
title: QA command line
slug: cli
section: Reference
order: 70
purpose: Verify Qavelys health, configuration, APIs, proof flows, builds, and deployments from a terminal.
keywords: cli, qa, health, doctor, deploy, json, artifacts
updated: July 29, 2026
---

The repository includes a read-only production QA CLI. Run it from the
repository root:

```bash
./bin/qavelys --help
```

## Fast checks

```bash
./bin/qavelys health
./bin/qavelys doctor
./bin/qavelys config check
./bin/qavelys auth check
./bin/qavelys api check
```

## Proof flow

```bash
./bin/qavelys flow run read-only-proof
```

This fetches the verified seed through the read-only B2 route, reads its
receipt, recomputes every integrity check, and cross-checks identity. It never
calls the generation route.

## Release checks

```bash
./bin/qavelys qa
./bin/qavelys qa full --timeout 300
./bin/qavelys deploy check \
  --environment production \
  --url https://origin.example
```

## Machine output

Add `--json` for a stable schema. Every substantive command writes:

- `artifacts/qa/summary.json`
- `artifacts/qa/summary.md`
- `artifacts/qa/junit.xml`

Warnings keep exit code `0`. Failed checks return exit code `1`.
