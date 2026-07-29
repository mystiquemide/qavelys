# PRD: Generative S3 Origin

## 1. Overview

Generative S3 Origin is a production-minded generative media origin for the Backblaze Generative Media Hackathon. It lets an existing app request a media object from a storage-like origin. If the object already exists in Backblaze B2, it is served immediately. If the object is missing, the origin reads generation intent from a rule file or key pattern, runs a Genblaze media pipeline, quality-checks the output, writes the approved asset and full provenance artifacts to B2, then serves the new object.

The product makes B2 part of the runtime mechanism: object existence, durable storage, metadata, manifest sidecars, rejected candidates, content-addressable keys, lifecycle prefixes, and later cache hits. Genblaze is the orchestration layer for generation, provider fallback, retries, and manifests.

## 2. Problem

AI media apps often treat object storage as a passive upload target. That misses the real production problem: teams need durable generated assets, reproducible lineage, quality control, retry/fallback behavior, and a workflow that plugs into existing sites without forcing users into a new dashboard.

Today, a missing hero image, product shot, social card, or explainer thumbnail is a manual task. Someone writes a prompt, generates variants, downloads files, uploads them, records what happened, and fixes links. That does not scale and it is hard to audit.

## 3. Target Users

- Developers maintaining content-heavy sites, docs, ecommerce pages, or learning portals.
- Small product teams that need launch media without a creative ops suite.
- AI media builders who need a production proof of B2 + Genblaze orchestration.
- Backblaze hackathon judges evaluating whether B2 and Genblaze are used meaningfully.

## 4. Core Value Proposition

Turn missing media objects into durable, verified B2 assets automatically.

The user changes an asset origin or calls a predictable endpoint, then requested media either serves from B2 or generates itself through a controlled Genblaze pipeline. Every approved and rejected artifact is stored with a traceable receipt.

## 5. Goals

- Show meaningful B2 orchestration beyond simple uploads.
- Show Genblaze as a real multi-step, provider-aware pipeline layer.
- Build one complete workflow that works before the August 3, 2026 deadline.
- Make the demo understandable in under three minutes.
- Keep the product useful outside the hackathon.

## 6. Non-Goals

- Full S3 protocol completeness.
- Full CDN replacement.
- Full creative asset management dashboard.
- Multi-tenant billing, teams, auth, or enterprise permissions.
- Full video editor or prompt studio.
- Live production deployment without user approval.

## 7. MVP Scope

### Must

- Request endpoint for a media key, for example `/origin/{bucket}/{key}` or `/assets/{key}`.
- B2 existence check for the requested object.
- B2 serve path when object exists.
- Generation rule lookup from `rules.json` or key pattern.
- Genblaze pipeline for at least one strong media type, preferably image plus optional short video or audio.
- Quality gate that scores candidates against configured criteria and promotes the best one.
- B2 writes for approved asset, rejected candidates, manifest, and receipt JSON.
- Verification endpoint or page for a generated object URL.
- Demo site with missing assets that populate on first request.

### Should

- Content-addressable key option using SHA-256.
- Provider fallback path visible in receipt.
- Lifecycle prefix for rejected candidates.
- Simple run history view.
- README-ready evidence: provider/model list, B2 usage explanation, Genblaze usage explanation.

### Could

- GitHub Action or deploy hook integration.
- Signed URL generation.
- Multiple generation templates: hero image, product card, social preview.
- Public receipt page with copyable proof.

## 8. User Stories

| ID | User Story | Acceptance Criteria | Priority |
|---|---|---|---|
| U1 | As a developer, I can request a missing media key and receive a generated asset. | First request generates and stores the asset. Second request serves the stored B2 object. | Must |
| U2 | As a developer, I can define generation intent outside code. | `rules.json` maps key patterns to prompt, media type, provider preferences, and quality criteria. | Must |
| U3 | As a judge, I can see B2 doing real orchestration work. | Demo shows existence check, object write, sidecar manifest, rejected prefix, and durable final URL. | Must |
| U4 | As a judge, I can see Genblaze doing real pipeline work. | Demo shows multi-step generation, provider metadata, fallback or retry, and manifest output. | Must |
| U5 | As a reviewer, I can verify an asset lineage. | `/verify` returns prompt, provider, model, timestamps, hashes, B2 paths, quality decision, and manifest status. | Must |
| U6 | As a builder, I can explain failure handling. | Failed candidates are stored separately and lifecycle/delete policy is documented. | Should |

## 9. RICE Backlog

| Feature | Reach | Impact | Confidence | Effort | RICE | Notes |
|---|---:|---:|---:|---:|---:|---|
| B2 object exists/serve/write path | 10 | 5 | 0.9 | 3 | 15.0 | Core sponsor mechanism |
| Genblaze generation pipeline | 10 | 5 | 0.8 | 4 | 10.0 | Core sponsor mechanism |
| Rules-driven generation | 8 | 4 | 0.8 | 2 | 12.8 | Makes it plug-and-play |
| Quality gate promotion/reject flow | 8 | 4 | 0.75 | 3 | 8.0 | Production readiness signal |
| Receipt and verify endpoint | 8 | 4 | 0.85 | 2 | 13.6 | Demo clarity |
| Demo site with missing assets | 10 | 4 | 0.9 | 2 | 18.0 | Demo punch |
| Full signed S3 proxy compatibility | 5 | 5 | 0.45 | 6 | 1.9 | High risk, optional |
| Run history dashboard | 5 | 3 | 0.7 | 3 | 3.5 | Useful but not core |

## 10. KPIs

- First request generates an asset and writes it to B2.
- Second request serves the already-stored B2 asset without generation.
- At least one quality rejection is visible in the demo or receipt.
- At least one Genblaze manifest or equivalent run receipt is stored and verified.
- Demo completes in under three minutes.
- README clearly explains B2 and Genblaze usage.

## 11. Thin Full V1

The thin full V1 is one working origin flow:

1. Demo page requests three missing assets.
2. Origin checks B2 and sees misses.
3. Rule engine resolves generation intent for each key.
4. Genblaze generates candidates.
5. Quality gate selects approved output and stores rejects.
6. B2 stores final assets, manifests, receipts, and content hashes.
7. Demo page reload shows assets as normal durable media.
8. Verify page proves lineage for one final object.

## 12. Technical Assumptions

- Backend: Python FastAPI is the likely fastest fit because Genblaze is a Python SDK.
- Storage: Backblaze B2 through S3-compatible API.
- Frontend: minimal static page or lightweight Next.js/Vite page, built after backend.
- Queue: local async/background tasks for MVP, no external queue unless needed.
- Database: avoid unless required. B2 receipt JSON can be the system of record for MVP.

## 13. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Full S3 signature proxy takes too long | High | Use public origin endpoint first, document S3-compatible B2 storage underneath |
| Provider/API keys lag | High | Build provider abstraction and deterministic local fixture only until real keys arrive |
| Genblaze SDK behavior differs from docs | Medium | Inspect installed package/types/examples before implementation |
| Dashboard scope creep | Medium | Keep UI to demo page + verify page only |
| Generated media quality is weak live | Medium | Use curated prompts, sample inputs, and quality gate retries |

## 14. Required Approvals

Master Forge Phase 1 stops here. User approval is required before Phase 2 architecture, design, tasks, `.env.example`, or implementation planning continues.
