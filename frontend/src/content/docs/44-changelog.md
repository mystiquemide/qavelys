---
title: Changelog
slug: changelog
section: Operations
order: 160
purpose: Track release-level product, security, documentation, and deployment changes.
keywords: changelog, release, version, migration, deprecation
updated: July 29, 2026
---

## 0.1.0 - July 29, 2026

### Features

- Added the B2-first generative asset origin.
- Added Groq prompt refinement with deterministic fallback.
- Added Genblaze and NVIDIA candidate generation.
- Added deterministic quality selection and reject retention.
- Added canonical success and failure receipts.
- Added source, manifest, final, receipt, and reject hash verification.
- Added landing, Studio, receipt, history, and server-rendered report views.
- Added a searchable in-app Diátaxis documentation portal.

### Security

- Added strict asset-key validation and allowlisted prefixes.
- Added a production-required generation bearer access code.
- Added per-client hourly, global minute, and global daily miss quotas.
- Added secret-safe health flags and error receipts.
- Added browser security headers and non-root container execution.

### Fixes

- Capped refined prompts below the NVIDIA provider boundary.
- Normalized provider image formats before promotion.
- Prevented read-only UI flows from starting generation.
- Prevented concurrent requests for one key from generating twice.
- Removed idle per-key locks.

### Breaking changes

- FastAPI's interactive OpenAPI explorer moved from `/docs` to `/api/docs`. The in-app product documentation now owns `/docs`.

### Migration

Update bookmarks or tooling that used `/docs` for Swagger UI to `/api/docs`. The OpenAPI JSON remains at `/openapi.json`.

### Deprecations

None.

## Versioning strategy

The application is pre-1.0. Route and receipt schema changes should be recorded here. Breaking HTTP changes require a migration note and should preserve existing stored receipt readability.
