---
title: Generate your first asset
slug: first-asset
section: Tutorials
order: 20
purpose: Run one authenticated generation, verify its receipt, and prove the second request is a B2 hit.
keywords: generate, asset, receipt, hit, miss, curl
updated: July 29, 2026
---

This tutorial performs a real provider-backed generation. It can consume NVIDIA and Groq quota.

## Before you start

Complete the [local quickstart](/docs/quickstart). Keep the backend running at `http://127.0.0.1:8000`.

Set a unique key and your private access code:

```bash
export QAVELYS_URL=http://127.0.0.1:8000
export QAVELYS_ACCESS_CODE='replace-with-your-code'
export ASSET_KEY="demo/first-$(date +%s).png"
```

## 1. Request the missing key

```bash
curl --fail-with-body \
  -D /tmp/qavelys-headers.txt \
  -o /tmp/qavelys-first.png \
  -H "Authorization: Bearer ${QAVELYS_ACCESS_CODE}" \
  "${QAVELYS_URL}/assets/${ASSET_KEY}"
```

The first response should include:

```text
X-Origin-Cache: MISS-GENERATED
X-Origin-Run-Id: <uuid>
X-Origin-Receipt: /api/runs/<uuid>
X-Origin-Asset-SHA256: <sha256>
```

Save the `X-Origin-Run-Id` value.

## 2. Verify the run

```bash
curl --fail-with-body \
  "${QAVELYS_URL}/api/verify/<run-id>"
```

Expected output has `"verified":true`. The response independently checks the receipt, final object, Genblaze manifest, source snapshots, and reject hashes.

## 3. Request the same key again

```bash
curl --fail-with-body \
  -D /tmp/qavelys-hit-headers.txt \
  -o /tmp/qavelys-second.png \
  -H "Authorization: Bearer ${QAVELYS_ACCESS_CODE}" \
  "${QAVELYS_URL}/assets/${ASSET_KEY}"

cmp /tmp/qavelys-first.png /tmp/qavelys-second.png
```

The response should include `X-Origin-Cache: HIT`, and `cmp` should return exit code `0`.

## What happened

```mermaid
sequenceDiagram
  participant Client
  participant Origin as Qavelys
  participant B2
  participant Gen as Groq + Genblaze
  Client->>Origin: GET /assets/key + Bearer code
  Origin->>B2: Read final/key
  B2-->>Origin: Not found
  Origin->>Gen: Refine and generate candidates
  Gen-->>Origin: Candidate media
  Origin->>B2: Store sources, manifest, rejects, receipt, final
  Origin-->>Client: MISS-GENERATED
  Client->>Origin: GET same key
  Origin->>B2: Read final/key
  B2-->>Origin: Stored media
  Origin-->>Client: HIT
```

## Common failures

- `401`: add the bearer access code.
- `403`: use the configured access code.
- `404`: choose a key matched by `rules.json`.
- `429`: wait for the `Retry-After` duration.
- `502`: inspect the failure receipt URL from the response headers.

See [Troubleshooting](/docs/troubleshooting) for diagnostic steps.
