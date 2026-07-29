---
title: FAQ
slug: faq
section: Operations
order: 150
purpose: Answer common product, integration, security, storage, and deployment questions.
keywords: faq, questions, s3, cost, cache, privacy, sdk
updated: July 29, 2026
---

## Is Qavelys a complete S3 proxy?

No. It exposes an HTTP asset-origin route and uses B2's S3-compatible API internally. It does not accept S3 signatures or implement bucket APIs.

## Does opening the website generate media?

No. Landing, receipt, history, report, and stored-asset preview routes are read-only. Generation happens only through `/assets/{key}` on a B2 miss.

## Why does the generation route use GET?

The product models media as an addressable origin key. The first request materializes a missing object, and later requests retrieve it. This is deliberate but means callers must avoid automatic crawlers reaching protected generation URLs.

## Is there an SDK?

No. Use the documented HTTP API and OpenAPI schema. The repository currently has no published JavaScript, Python, Go, Rust, Java, or C# SDK.

## Is there a CLI?

The repository includes focused backend verification scripts. A unified public CLI is not part of the current product contract unless documented in the CLI reference after implementation.

## Where is state stored?

Completed assets and evidence live in Backblaze B2. Active key locks and generation quota counters live in process memory.

## Are receipts signed?

No. They are linked with SHA-256 hashes and B2 metadata. Qavelys does not claim cryptographic signing or content credentials.

## Can I delete rejects automatically?

A lifecycle proposal exists, but no rule is applied. Deleting rejects reduces evidence retention. Review and approve the policy before applying it.

## Why is `Cache-Control` set to `no-store`?

It keeps the demo honest by making the second request reach Qavelys and prove a B2 hit. A production CDN policy can be added later with tested invalidation.

## Can I run multiple app instances?

Not with the same quota and idempotency guarantees. Add distributed coordination and rate limiting first.

## Does Qavelys store prompts?

Yes. Original and refined prompt provenance is part of the receipt and source evidence. Do not use confidential prompts in a public demo.

## What happens if Groq is unavailable?

Prompt refinement falls back to the original rule prompt within a bounded timeout. The receipt records the fallback status.

## What happens if every candidate fails quality checks?

Generation fails, and Qavelys writes a safe failure receipt. It does not promote an invalid candidate.

## Can Cloudflare Workers run the Python backend directly?

No. The existing image needs Cloudflare Containers or another compatible container host. Cloudflare Containers require the Workers Paid plan.
