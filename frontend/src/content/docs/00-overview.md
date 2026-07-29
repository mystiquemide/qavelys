---
title: Qavelys documentation
slug: overview
section: Start
order: 0
purpose: Learn how Qavelys turns a missing media key into a verified Backblaze B2 asset.
keywords: overview, generative origin, b2, genblaze, nvidia, groq
updated: July 29, 2026
---

Qavelys is a generative media origin. An application requests a media key. Qavelys checks Backblaze B2 first. A stored object is returned immediately. A missing object is generated, validated, stored with evidence, and returned.

The same key becomes an ordinary B2 hit on every later request.

## Choose a path

- [Run the quickstart](/docs/quickstart) to start Qavelys locally.
- [Generate your first asset](/docs/first-asset) to exercise the miss-to-hit flow.
- [Configure generation access](/docs/authentication) before exposing the service.
- [Read the API reference](/docs/api) when integrating an application.
- [Understand the architecture](/docs/architecture) before changing the pipeline.

## What Qavelys includes

| Capability | Implementation |
| --- | --- |
| Storage | Private Backblaze B2 bucket through its S3-compatible API |
| Prompt refinement | Groq with a bounded fallback to the original rule prompt |
| Generation | Genblaze with NVIDIA NIM |
| Quality gate | Format, dimensions, size, and candidate selection |
| Evidence | B2 receipts, source snapshots, hashes, manifests, and rejects |
| Generation auth | Shared bearer access code |
| Abuse controls | Per-client hourly, global minute, and global daily miss limits |

## Product boundaries

Qavelys is not a complete S3 protocol proxy. It exposes a focused HTTP asset origin at `GET /assets/{key}`. It does not implement AWS Signature Version 4, bucket operations, multipart upload, user accounts, SDKs, a database, or a background queue.

The service uses one application process for the hackathon deployment. Rate counters and per-key locks are process-local. Completed state is durable because receipts and media live in B2.

## Request lifecycle

```mermaid
flowchart LR
  A[Request asset key] --> B{Final object in B2?}
  B -->|Yes| C[Return HIT]
  B -->|No| D[Authorize and apply quota]
  D --> E[Refine with Groq]
  E --> F[Generate with Genblaze and NVIDIA]
  F --> G[Validate candidates]
  G --> H[Store evidence and final asset]
  H --> I[Return MISS-GENERATED]
```

## Safe public surfaces

Opening the landing page, recent-run history, a receipt, a run report, or a stored asset preview cannot start generation. Those views use read-only routes. Only an explicit request to `/assets/{key}` can generate on a miss.

> Keep the generation access code private. Public proof routes are designed for review, but receipts contain generation prompts and should not include confidential material.

## Related pages

- [Core concepts](/docs/core-concepts)
- [Security model](/docs/security)
- [Storage and verification](/docs/storage-verification)
