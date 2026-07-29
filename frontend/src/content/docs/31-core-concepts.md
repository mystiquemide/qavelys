---
title: Core concepts
slug: core-concepts
section: Explanations
order: 100
purpose: Learn how keys, hits, misses, candidates, receipts, and verification relate.
keywords: concepts, keys, cache, candidate, receipt, provenance
updated: July 29, 2026
---

## Asset key

An asset key is the caller-facing path, such as `product/hero.png`. Qavelys validates it before any external call. The durable final object is stored at `final/{asset_key}`.

Keys must use an allowed prefix and safe ASCII path characters. Absolute paths, empty segments, `.` and `..`, backslashes, control characters, oversized segments, and oversized total keys are rejected.

## HIT

`HIT` means the final object already existed in B2. Qavelys returned those bytes without calling Groq, Genblaze, or NVIDIA, and without consuming generation quota.

## MISS-GENERATED

`MISS-GENERATED` means no final object existed. Qavelys completed the generation and evidence pipeline, then returned the promoted winner.

## Candidate and winner

A rule asks Genblaze to produce one or more candidates. The quality gate validates each candidate. One passing candidate becomes the winner. Other valid candidates are retained as rejects with decision metadata.

## Receipt

A receipt is the canonical JSON record for a run. It links the asset key, rule, prompt refinement, provider, model, B2 objects, quality decision, and hashes.

Receipts are hash-verifiable, not cryptographically signed. Their canonical hash is stored in B2 object metadata and on the final object.

## Verification

`GET /api/verify/{run_id}` recomputes evidence from stored objects. It checks more than route availability. A successful HTTP response can still contain `"verified":false` if an artifact changed.

## Read-only proof

`GET /api/assets/{key}` can read only `final/{key}`. It never invokes generation. The landing page, Studio previews, receipt pages, and history use this safe path.
