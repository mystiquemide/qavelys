---
title: Security model
slug: security
section: Operations
order: 120
purpose: Operate Qavelys with safe secrets, protected generation, bounded input, and honest security claims.
keywords: security, secrets, threat model, owasp, headers, rotation
updated: July 29, 2026
---

Qavelys protects paid generation and backend credentials while keeping proof routes public for review.

## Threat model

| Threat | Control |
| --- | --- |
| Anonymous generation spend | Required bearer access code |
| Token guessing | Constant-time comparison and high-entropy token |
| Excess generation | Three layered miss-only quotas |
| Path traversal or unsafe keys | Strict normalization and allowlisted prefixes |
| Credential leakage | Runtime-only secrets and presence flags |
| Provider error leakage | Safe error receipts |
| Stored artifact tampering | SHA-256 verification across receipt artifacts |
| Browser embedding | `X-Frame-Options: DENY` |
| MIME confusion | `X-Content-Type-Options: nosniff` |

## Secrets

Keep these values in the deployment secret store:

- `BACKBLAZE_B2_KEY_ID`
- `BACKBLAZE_B2_APPLICATION_KEY`
- `NVIDIA_API_KEY`
- `GROQ_API_KEY`
- `ORIGIN_GENERATION_TOKEN`

Do not put them in source, frontend environment variables, screenshots, receipts, logs, or command history.

## Input validation

Asset keys are restricted before storage and provider calls. Query limits are bounded by FastAPI validation. Image parsing enforces byte and pixel limits, and malformed candidates are rejected independently.

## Authentication boundaries

The bearer code protects generation only. It does not protect public receipts, reports, health, history, or stored-asset reads. Do not put confidential prompts or customer data into a public deployment.

## Hash claims

SHA-256 checks detect changed stored bytes. They do not prove who created an asset and are not digital signatures, content credentials, or an immutable ledger.

## Operational recommendations

1. Rotate secrets on a regular schedule and after any suspected exposure.
2. Use a bucket-scoped B2 key with only required capabilities.
3. Keep one process for the current quota semantics.
4. Add edge identity and distributed rate limiting before broad public access.
5. Monitor repeated `401`, `403`, `429`, and `502` responses.
6. Keep dependency and secret scans in CI.

## OWASP considerations

The application addresses common injection, access-control, secret, and misconfiguration risks at its narrow HTTP boundary. It has not undergone a third-party penetration test and makes no compliance certification claim.
