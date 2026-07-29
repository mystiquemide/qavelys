---
title: Architecture
slug: architecture
section: Explanations
order: 90
purpose: Understand the request path, component boundaries, concurrency model, and deployment tradeoffs.
keywords: architecture, fastapi, react, concurrency, deployment, components
updated: July 29, 2026
---

Qavelys ships as one container. FastAPI owns API routes and serves the built React single-page application. Backblaze B2 is the durable state store.

## Components

| Component | Responsibility |
| --- | --- |
| React application | Landing, Studio, receipts, history, and documentation |
| FastAPI | HTTP contracts, auth, response headers, reports, and SPA serving |
| Rule engine | Safe key normalization and rule selection |
| Groq refiner | Bounded prompt refinement with fallback |
| Genblaze adapter | Multi-step generation pipeline and native manifest |
| NVIDIA NIM | Image generation |
| Quality gate | Candidate validation and winner selection |
| B2 adapter | S3-compatible object reads, writes, metadata, and listing |

```mermaid
flowchart TB
  Browser[Browser or HTTP client] --> Worker[Cloudflare Worker router]
  Worker --> Container[Qavelys FastAPI container]
  Container --> B2[Private Backblaze B2]
  Container --> Groq[Groq API]
  Container --> Genblaze[Genblaze pipeline]
  Genblaze --> Nvidia[NVIDIA NIM]
  Genblaze --> B2
```

## Concurrency

The process keeps one lock per active normalized key. If concurrent requests miss the same key, one generates while the others wait. After the first request stores the final object, waiting requests return a B2 hit.

Idle key locks are removed. Locks and quotas reset when the process restarts.

## State

There is no database. B2 stores:

- source input and matched rule snapshots
- native Genblaze manifests and generated candidates
- non-winning candidates
- promoted final media
- success and failure receipts
- by-key receipt pointers

This design keeps completed evidence durable across restarts.

## Deployment

The current Docker image requires a Linux Python runtime and native Python dependencies. Cloudflare Workers alone cannot run this image. Cloudflare Containers can route a Worker to the image on the Workers Paid plan.

A single named container preserves the process-local lock and quota semantics used by the demo. Broader scale requires a distributed limiter and coordination layer.

## Tradeoffs

- `Cache-Control: no-store` makes B2 behavior visible in demonstrations but gives up browser and edge caching.
- Public receipts improve reviewability but can expose non-secret prompts.
- A shared access code is simple for reviewers but does not provide per-user identity.
- Deterministic quality checks are explainable but do not judge subjective visual quality.
