# Qavelys Memory

## Project Identity
- Final name: Qavelys
- Pronunciation: KAV-eh-liss
- Tagline: Generate once. Serve from B2.
- Naming status: locked on 2026-07-29 after exact-name, GitHub, npm, PyPI, DNS, social-index, phonetic, and indexed trademark checks found no prior product or brand usage.
- Hackathon: Backblaze Generative Media Hackathon
- Deadline: August 3, 2026 at 5:00 PM EDT
- Core concept: a drop-in S3-compatible generative media origin. Missing objects are generated through Genblaze, quality-gated, stored in Backblaze B2 with manifests and receipts, then served as ordinary durable objects on later requests.

## Current Decision
- Approved direction: Qavelys, a generative media origin with deterministic validation and verifiable run receipts.
- Primary judge thesis: B2 is the mechanism, not just a dump bucket.
- Fallback if S3 protocol handling burns too much time: public generative asset origin with B2-compatible storage underneath, then Quality Gate + RunVault receipts as the safe version.

## Hackathon Signals
- Judges reward real-world utility, production readiness, meaningful B2 orchestration, and meaningful Genblaze usage.
- Avoid generic prompt-to-video, ad generator, dubbing, podcast clipper, and basic content repurposing apps because these are crowded and make B2 look like passive storage.
- Strong demo path: a site has missing media assets, the origin generates them on first request, stores all outputs and manifests in B2, then subsequent requests are normal cache hits.

## Architecture Decisions
- Backend first, frontend last.
- Checkpoint policy: after every milestone or checkpoint, update `memory.md`, commit, and push to the private GitHub repo.
- GitHub repo policy: private repository, commits authored by MystiqueMide, no AI co-author metadata.
- Boilerplate decision: skipped. User clarified there is no need for boilerplate because this project has a fresh private repo. The fresh repo is the source of truth.
- Thin full V1: one complete end-to-end journey from missing object request to stored verified media object.
- Use B2 S3-compatible API for object existence checks, writes, metadata, hierarchy, and retrieval.
- Use Genblaze for multi-step generation and provider fallback.
- Store sidecar manifests and reject artifacts in B2.
- Expose a minimal verification page or endpoint showing lineage, hashes, provider/model metadata, quality decision, and B2 object references.

## API Key Status
- GitHub access: authenticated as mystiquemide.
- Backblaze B2 keys: present as of 2026-07-29 in local `.env.local`. Secret values were not printed.
- Genblaze/provider keys: `NVIDIA_API_KEY` present as of 2026-07-29 in local `.env.local`. NVIDIA NIM replaced paid GMI Cloud generation after the GMI account returned HTTP 402 for insufficient credits.
- Groq key: `GROQ_API_KEY` present as of 2026-07-29 in local `.env.local`. User replaced OpenAI/Anthropic with Groq, so Groq is the required LLM quality/reasoning key.
- OpenAI/Anthropic keys: removed from required key gate as of 2026-07-29.

## Known Gotchas
- S3 signature compatibility may be the highest-risk part of the build. If full signed proxy support slips, ship a public generative origin endpoint first.
- Do not overbuild a dashboard. The evidence UI supports the origin, it is not the primary product.
- Do not use mock or fake provider data after real SDKs and keys are available.
- Do not push or deploy without explicit approval.
- Recording tool check: Recordly and CapCut are not installed in this VPS environment as of 2026-07-29. This does not block backend build, but demo recording/editing needs a local/desktop tool path later.

## Project Structure
```text
backend/
  app/
    config.py
    main.py
  tests/
    test_health.py
  requirements.txt
docs/
  ARCHITECTURE.md
  DESIGN.md
  GAP_REVIEW.md
  PRD.md
  TASKS.md
  WIN_PLAN.md
memory.md
.env.example
```

## Verification Log
- 2026-07-29: Task 2 backend foundation test passed with `PYTHONPATH=backend PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest backend/tests/test_health.py -q`. Result: `1 passed in 0.36s`.
- 2026-07-29: Task 2 `/health` curl passed against local FastAPI server. Result reported `b2.configured=true`, `genblaze.configured=true`, and `groq.configured=true` with secret-safe presence flags only.
- 2026-07-29: Task 3 B2 adapter contract tests passed. The adapter supports `PUT`, `HEAD`, `GET`, SHA-256 verification, object metadata, and paginated prefix listing.
- 2026-07-29: Task 3 live B2 check is blocked by configuration. The configured `s3.us-west-005.backblazeb2.com` endpoint does not resolve, and Backblaze rejects the configured key ID through both native and S3-compatible authentication. No live fixture was written.
- 2026-07-29: Task 3 live B2 check passed after correcting the endpoint to `s3.us-east-005.backblazeb2.com` and replacing a mistakenly used bucket ID with the application key ID. The check wrote `_checks/task3/df7a90519866456d88d97d4033050705.txt`, read 52 bytes, verified SHA-256 `25eeb035ecfdac27ff7bb4626fc1bcb8281bf18bdcbd6715644ab2775dcdd07f`, verified metadata, and verified prefix listing.
- 2026-07-29: Task 4 rule engine test suite passed as part of the full backend suite. Result: `16 passed in 0.58s`, covering rule match, no match, prompt rendering, unsafe paths, allowlisted prefixes, single-segment glob behavior, rules file loading, schema validation, and stable rule hashing.
- 2026-07-29: Task 5 full backend suite passed. Result: `20 passed in 0.61s`, covering first-request generation, second-request storage hit, bad keys, missing rules, and serving existing objects after generation rules change.
- 2026-07-29: Task 5 live origin check passed against B2 with `demo/task5-8382b1d8976a4c6f89826b94aa0e686a.png`. First response was `MISS-GENERATED`, second response was `HIT`, both returned run `run_20260729T095049Z_9f2d53f3ad`, 6,997 identical bytes, and SHA-256 `cede8d4f279c1318e747b62b9a9eb8234286ce0f5c5e82801080f096083ae2cb`.
- 2026-07-29: Task 6 Genblaze integration tests passed as part of the full backend suite. Result: `22 passed in 0.80s`, covering promoted-asset provider/model/manifest evidence and secret-safe provider failure receipts.
- 2026-07-29: Task 6 live Genblaze request reached `GMICloudImageProvider` with `seedream-5.0-lite`, but GMI Cloud returned HTTP 402 for insufficient credits. No live image or success manifest was produced. Two secret-safe error receipts were verified under `receipts/errors/` in B2.
- 2026-07-29: Task 6 completed after switching the Genblaze image provider to NVIDIA NIM. `black-forest-labs/flux.1-schnell` timed out in both Genblaze and a bounded direct API check, so the live model was changed to `black-forest-labs/flux.2-klein-4b`.
- 2026-07-29: Task 6 live origin check passed with `demo/task5-f366d2d7cbae4d1dba3bd825aac59620.png`. First response was `MISS-GENERATED`, second response was `HIT`, run ID was `e25717e9-68c4-4e8b-8905-835008033658`, and both responses returned identical bytes with SHA-256 `a71d0dc6d9521c469c4d53ac01f2518aaca54d003df95ade333f449ddb575568`.
- 2026-07-29: Independent B2 verification confirmed the promoted object is a real `1328x800` PNG, 1,121,679 bytes, with `nvidia-image` and `black-forest-labs/flux.2-klein-4b` metadata. Its Genblaze manifest exists at `genblaze/runs/origin/2026-07-29/e25717e9-68c4-4e8b-8905-835008033658/manifest.json`. The backend suite passed with `23 passed in 0.68s`.
- 2026-07-29: Task 7 quality-gate tests passed as part of the full backend suite. Result: `25 passed in 0.73s`, including invalid dimension rejection, winner selection, non-winner evidence, true-format checks, and final-object quality metadata.
- 2026-07-29: Task 7 live quality-gate check passed with `demo/task5-4ffaa5e3fcd542af8a344c3ffdbd8583.png`. Genblaze generated two NVIDIA candidates in run `8d87ad69-7e4a-46bf-bab3-1d152f5181f5`; `candidate_1` was promoted and `candidate_2` was stored at `rejects/8d87ad69-7e4a-46bf-bab3-1d152f5181f5/candidate_2.png`.
- 2026-07-29: Independent B2 quality verification confirmed the reject is a different `1328x800` PNG with `origin-status=rejected` and `quality-reasons=not_selected`. The final object records one reject and the winner ID, while the verified Genblaze manifest contains two generation steps. The second origin request returned a B2 `HIT` with matching quality metadata.
- 2026-07-29: Task 8 receipt and verification tests passed as part of the full backend suite. Result: `26 passed in 0.74s`. The tamper test verifies a fresh run, changes the final object bytes without changing its metadata, then confirms `/api/verify/{run_id}` fails the final hash check.
- 2026-07-29: Task 8 live receipt check passed for run `0b6b9812-b07d-4e09-9627-0fbecc816f73`. The receipt SHA-256 is `ecdc1ef816c85118cbe7bbe25692a7aced68a17492552779f672d02abb576515`, and the receipt object metadata, final object metadata, and by-key pointer all reference that same hash.
- 2026-07-29: Independent live verification passed all checks: canonical receipt hash, receipt JSON, run ID, final object presence and hash, final-to-receipt link, Genblaze manifest canonical hash, and reject object hashes. The receipt includes the rendered prompt, provider/model, winner measurements, reject path/hash, final path, and manifest evidence.
- 2026-07-29: Task 9 judge proof page tests passed as part of the full backend suite. Result: `27 passed in 0.78s`. `/judge/{run_id}` renders the final asset, verification checks, B2 bucket and object paths, provider/model, manifest, rule, winner, dimensions, rejects, hashes, and a copyable origin request.
- 2026-07-29: Task 9 live page passed local HTTP checks for run `0b6b9812-b07d-4e09-9627-0fbecc816f73`; the HTML and final PNG both returned HTTP 200, and the page loaded in under two seconds locally.
- 2026-07-29: Task 9 visual checks passed in Chromium at `1440x1000` and `390x844`. The generated asset rendered at both sizes, all evidence remained readable, long object keys and hashes wrapped without overflow, and no UI elements overlapped.
- 2026-07-29: User paused further UI work after the judge proof checkpoint. The uncommitted Task 10 demo page was removed completely, the local UI server was stopped, and the worktree returned to the pushed `e180aed` state before backend hardening continued.
- 2026-07-29: Backend hardening checkpoint passed with `29 passed in 0.82s`. Added generation-rate enforcement, `429` plus `Retry-After: 60`, proof that B2 hits bypass the generation limit, and a concurrent duplicate-request test proving one generation plus one hit.
- 2026-07-29: The per-key concurrency test passed 20 consecutive runs. The per-key lock registry now reference-counts active users and removes idle locks, preventing arbitrary requested keys from accumulating permanent in-memory lock entries.
- 2026-07-29: Groq prompt-refinement tests and B2 source-record tests passed as part of the full backend suite. Result: `31 passed in 0.84s`. Groq success captures structured prompt output and token usage; timeout, quota, provider, or malformed-output failures fall back to the original rule prompt without storing provider error text.
- 2026-07-29: Live Groq refinement passed with `llama-3.3-70b-versatile`. The bounded check returned a changed generation prompt, a provider request ID, 176 prompt tokens, and 156 completion tokens without exposing prompt or key secrets.
- 2026-07-29: The complete live backend flow passed for run `6aed7975-1f92-47c2-a065-252e1c8a1b32`: Groq refinement, two Genblaze NVIDIA candidates, one rejected PNG, one promoted PNG, B2 success receipt, second-request `HIT`, and full verification.
- 2026-07-29: Independent B2 source verification confirmed `sources/6aed7975-1f92-47c2-a065-252e1c8a1b32/input.json` and `rule.json` exist, match their receipt hashes, and carry matching `source-sha256` metadata. `/api/verify` now includes and passes a `sources` integrity check.
- 2026-07-29: Receipt and API hardening passed with `39 passed in 0.91s`. Tests now start from verified runs and independently tamper with source records, final assets, success receipts, Genblaze manifests, and reject objects; each mutation fails its matching verification check.
- 2026-07-29: Failed generations now write canonical hashed receipts under `receipts/errors/`, return safe `X-Origin-Run-Id` and receipt lookup headers, and are available through `/api/runs/{run_id}` and `/api/verify/{run_id}` without exposing provider error messages.
- 2026-07-29: Live B2 run history passed with a five-run sample containing completed and failed runs. `/api/runs?limit=` reads receipt objects directly from B2, excludes by-key pointers, validates limits, and requires no database.
- 2026-07-29: Asset-key hardening now enforces allowlisted ASCII path characters, 128-byte path segments, and a 512-byte total limit before B2, Groq, or NVIDIA calls. API responses now include `nosniff`, frame-denial, no-referrer, and browser-permission security headers.
- 2026-07-29: Backend security audit passed with `41 passed`, no Bandit findings, no tracked credential patterns, no broken Python requirements, and a successful no-generation live B2 check. The existing run API verified true and its asset returned `HIT`.
- 2026-07-29: FastAPI, Starlette, pytest, and python-dotenv were upgraded past reported advisories. Pillow remains at 11.3.0 because current `genblaze-core` 0.3.8 requires Pillow below 12; the backend now avoids parsing over-limit payloads, caps decoded images at 16 million pixels, and rejects malformed candidates individually. This upstream dependency constraint must be rechecked before production.
- 2026-07-29: Backend operations checkpoint passed. The remote run-integrity command verified existing run `6aed7975-1f92-47c2-a065-252e1c8a1b32`, all receipt/final/manifest/reject/source checks passed, and the 727,998-byte final asset returned as a B2 `HIT`.
- 2026-07-29: The backend container built successfully, started as unprivileged user `origin`, and returned a secret-safe healthy response. GitHub Backend CI now runs tests, Bandit, tracked-secret scanning, dependency consistency, the documented dependency audit, and a container build.
- 2026-07-29: GitHub Backend CI run `30446759193` passed all steps in 50 seconds for backend completion commit `34292e5`.
- 2026-07-29: Full curl end-to-end testing exposed a real provider-boundary bug: Groq could return more than NVIDIA's 800-character prompt limit, causing a verified `provider_failure` receipt for run `2f91024f-7c1b-4e92-b210-bab399e1d2da`.
- 2026-07-29: The prompt boundary was fixed with a 780-character deterministic cap, whitespace normalization, explicit receipt provenance through `truncated`, and a Groq instruction to stay below 700 characters. The backend suite now passes with `43 passed`.
- 2026-07-29: The complete patched curl flow passed for run `3a6e355e-84ee-4049-9a51-96962a5b11b7`. The first request returned `MISS-GENERATED`; Groq refinement, two NVIDIA candidates, one reject, one winner, B2 writes, and receipt creation completed. The second request returned `HIT` with byte-identical 423,818-byte PNG content and SHA-256 `e50c57262c5a365df90a21bd1288f6171b6bc595a13eb7fb20c5d4bea045f444`.
- 2026-07-29: Independent curl verification passed receipt, run ID, final presence/hash/link, Genblaze manifest, reject, and source checks. The promoted image is a valid `1328x800` RGB PNG. Health, OpenAPI, run history, judge proof HTTP, invalid key, missing rule, invalid run ID, and query validation contracts returned expected responses.

## Session Log
- 2026-07-29: Loaded hackathon-master.
- 2026-07-29: GitHub auth gate passed as mystiquemide.
- 2026-07-29: Scout researched Backblaze Generative Media Hackathon and recommended RunVault.
- 2026-07-29: Idea-validation compared RunVault and external candidate lists. Best direction changed to Generative S3 Origin + Quality Gate + RunVault receipts.
- 2026-07-29: Project-naming started. Many candidates rejected due live brand/company/product collisions.
- 2026-07-29: Master Forge Phase 1 started with working project identity.
- 2026-07-29: Hackathon gap review saved to `docs/GAP_REVIEW.md`.
- 2026-07-29: Hackathon win plan saved to `docs/WIN_PLAN.md`.
- 2026-07-29: Master Forge Phase 2 created `docs/ARCHITECTURE.md`, `docs/DESIGN.md`, `docs/TASKS.md`, and `.env.example`.
- 2026-07-29: User confirmed operating rules: private GitHub repo, commit/push at every milestone, update `memory.md` at every checkpoint, backend first and frontend last.
- 2026-07-29: API key checkpoint failed. Required Backblaze B2, Genblaze/GMI, OpenAI, and Anthropic env vars were missing. Build paused at the API key gate.
- 2026-07-29: User asked why OpenAI/Anthropic were required and replaced them with Groq. Env contract now requires `GROQ_API_KEY` instead of OpenAI/Anthropic.
- 2026-07-29: API key checkpoint passed. Required Backblaze B2, GMI, and Groq variables are present in `.env.local`. Added `.gitignore` to keep local secrets out of commits.
- 2026-07-29: Step 5 boilerplate check corrected. User clarified not to use boilerplate because the project has a fresh private repo. Decision: no boilerplate import or reuse.
- 2026-07-29: Step 6 recording tool check completed. Recordly and CapCut are missing in VPS environment. Backend build can proceed, recording path must be handled later.
- 2026-07-29: Task 2 backend foundation completed. Added FastAPI app, config loader, secret-safe `/health`, requirements, and health test. Verified with pytest and curl.
- 2026-07-29: Task 3 implementation checkpoint completed. Added the B2 S3-compatible storage adapter, metadata and hash support, adapter contract tests, and a live verification script. Live verification remains blocked until the B2 endpoint and application key are corrected.
- 2026-07-29: Task 3 completed. Live B2 `PUT`, `HEAD`, `GET`, metadata, hash, and prefix listing all passed against `generative-s3-origin-demo`.
- 2026-07-29: Task 4 completed. Added strict `rules.json` parsing, anchored glob matching, `{key}` prompt rendering, canonical SHA-256 rule hashes, allowlisted-prefix enforcement, and rejection of unsafe asset keys.
- 2026-07-29: Task 5 completed. Added `/assets/{key}`, B2-first hit handling, per-key miss locking, deterministic valid PNG fixture generation, final-object metadata, and `X-Origin-Cache`, run ID, and asset hash response headers.
- 2026-07-29: Task 6 implementation checkpoint completed but live exit criterion remains open. Installed `genblaze` 0.4.5 with `genblaze-core` 0.3.8, `genblaze-gmicloud` 0.3.5, and `genblaze-s3` 0.3.6. Added the live GMI image pipeline, native Genblaze hierarchical B2 sink, manifest verification, candidate hash verification, final promotion evidence, and safe B2 failure receipts.
- 2026-07-29: Task 6 completed. Replaced the paid GMI adapter with `genblaze-nvidia` 0.3.3 and free NVIDIA NIM generation. Added isolated temporary staging, bounded provider timeouts, a current FLUX.2 model, supported landscape dimensions, and promotion-time image format normalization to prevent mislabeled JPEG bytes from being stored as PNG.
- 2026-07-29: Task 7 completed. Added deterministic quality checks for image readability, true format, dimensions, and byte size; generated the rule-configured candidate count through Genblaze; ranked passing candidates; promoted one winner; stored every non-winner under the B2 `rejects/` hierarchy with decision metadata; and exposed winner/reject evidence on the origin response.
- 2026-07-29: Task 8 completed. Added canonical success receipts, by-key receipt pointers, receipt SHA-256 metadata on both receipt and final objects, `/api/runs/{run_id}`, and tamper-aware `/api/verify/{run_id}` checks for receipt, final, manifest, and reject integrity.
- 2026-07-29: Task 9 completed. Added a responsive server-rendered `/judge/{run_id}` proof page driven by live B2 receipt and verification data, with the generated final asset as the primary visual and no separate frontend data store.
- 2026-07-29: Backend hardening checkpoint completed while Task 10 UI remains paused. The configured `ORIGIN_MAX_GENERATIONS_PER_MINUTE` now applies only to new B2 misses, concurrent duplicate requests remain idempotent, and idle key locks are cleaned up.
- 2026-07-29: Groq and B2 source-provenance backend checkpoint completed. Groq is accurately implemented as a bounded pre-Genblaze prompt refiner, not mislabeled as a Genblaze provider. Every completed run stores original/refined prompt provenance and the canonical matched rule under `sources/{run_id}/`, and receipt verification covers both source hashes.
- 2026-07-29: Receipt, API, and request-boundary hardening checkpoint completed. Both success and failure receipts are API-accessible and hash-verifiable, B2-backed run history is available, artifact-specific tamper checks are covered, and unsafe key shapes are rejected before external calls.
- 2026-07-29: Backend dependency and security checkpoint completed. Patched framework and tooling versions are pinned, tests run from the repository root, malformed provider images no longer abort valid candidates, and live B2 integrity was reverified without spending generation credits.
- 2026-07-29: Backend operations checkpoint completed. Added backend setup/API/security runbooks, a tested public-API integrity checker, secret-safe runtime events, a non-root container, Backend CI, and a reject-only lifecycle proposal. No lifecycle rule was applied and no service was deployed.
- 2026-07-29: Curl end-to-end backend checkpoint completed. A live prompt-limit failure was captured and verified, fixed at the provider boundary, and followed by a complete live miss-to-generation-to-B2-hit flow with all integrity checks passing.
- 2026-07-29: Final project name locked as Qavelys. The final validation found no exact web, GitHub, npm, PyPI, DNS, indexed social, phonetic, or indexed trademark collision. Historical B2 bucket and run identifiers remain unchanged because they are infrastructure evidence, not current branding.
- 2026-07-29: Frontend engineering handoff completed in `docs/FRONTEND_HANDOFF.md`. It records the verified backend evidence, API and header contracts, asset-key rules, same-origin requirement, honest product claims, required interface states, acceptance criteria, security boundaries, and checkpoint policy without exposing secrets.
- 2026-07-29: Frontend plan folded into `docs/FRONTEND_PLAN.md` after Good Fella teardown + SR-71 mapping + page-planning product audit. Decisions: no Unsplash/stock as product media; keep backend `/judge/{run_id}` as external proof. Build waits on explicit approval.
- 2026-07-29: User required a landing page before the product. Updated `docs/FRONTEND_PLAN.md`: Landing `/` (proof-led entry) → Origin Studio `/studio` → Receipt `/runs/:runId` + History + Health pill. Landing is short and CTA-driven, not a multi-page marketing site. Unsplash still out.
- 2026-07-29: Frontend Gate 0 complete. Scaffolded `frontend/` with Vite + React + TypeScript + Tailwind v4, design tokens (cream/brand/ok/danger), DM Sans + Geist Mono, same-origin Vite proxy to `127.0.0.1:8000`, relative `/health` client + `useHealth` poll, `HealthPill`, `AppShell`, router stubs for `/`, `/studio`, `/runs/:runId`. `npm run build` passes. Gate 1 (full landing) next after review.
- 2026-07-29: Frontend Gate 1 complete. Landing `/` ships hero, four-step open pipeline, verified proof strip (handoff seed facts), real B2 proof image via `/assets/{seed key}` when backend online, primary CTA to `/studio`, secondary links to receipt + judge page, underline wipe links, solid brand CTAs. No Unsplash. Build green. Gate 2 next: studio shell polish.
- 2026-07-29: User requested strict SR-71 re-run of landing. Audit written to `docs/SR71_LANDING.md`. Landing body stripped (L0). L1 nav rebuilt: open editorial header, hairline under nav, no logo tagline on landing, health as dot+label (no pill chrome). STOPPED for review before L2 hero.
- 2026-07-29: Brand mark generated and shipped. Concept: media frame + origin Q in brand orange `#FB460D`. Assets: `frontend/public/favicon.svg` (dark tile for browser tab), `frontend/public/logo.svg`, raster refs in `frontend/public/brand/`, inline `BrandMark` in LandingHeader + AppShell.
- 2026-07-29: SR-71 L2 Hero shipped (LandingHero). Open canvas 7/5 grid, large headline, solid CTA + verified-run link, real B2 seed media with hairlines only (no card). L1 preserved. STOP for review before L3 How it works.
- 2026-07-29: User-facing "judge" language removed from the frontend. Menu and receipt links now say "Run report" / "Open run report". Backend path `/judge/{runId}` unchanged. Gate-shell stub copy cleaned from Studio and Receipt.
- 2026-07-29: Local backend started on `127.0.0.1:8000` with project `.venv`. `/health` returns 200 with B2/Genblaze/Groq configured. Frontend proxy `/health` also 200.
- 2026-07-29: SR-71 L2 approved by user review. L3 How it works shipped (`LandingHowItWorks`): four open hairline rows (Request, B2 miss, Generate and validate, Store then HIT), no cards, professional product copy. Build green. STOP for review before L4 Proof strip.
- 2026-07-29: SR-71 L3 approved. L4 Proof strip shipped (`LandingProofStrip`): verified seed facts as open hairline rows (asset key, run ID, MISS/HIT, provider, winner, dimensions, SHA), links to receipt and run report, no cards or invented metrics. Build green. STOP for review before L5 Footer CTA.
- 2026-07-29: SR-71 L4 approved. L5 Footer CTA shipped (`LandingFooterCta`): Ready to run a key, Open origin studio, Open run report, tagline close. No pricing/newsletter. Build green. STOP for review before L6 full-page review.
- 2026-07-29: SR-71 L5 approved. L6 full-page review PASS (`docs/SR71_LANDING_L6_REVIEW.md`). Landing complete: L1 nav through L5 footer. Minor polish: professional API-unavailable copy, footer bottom padding. Frontend and backend health verified 200. Next: Origin Studio product UI.
- 2026-07-29: Hallmark audit (`docs/HALLMARK_AUDIT.md`): 0 critical · 4 major · 6 minor. Landing not AI-slop; main risk is polished entry into stub studio. Website UX audit (`docs/WEBSITE_UX_AUDIT.md`): Overall Strong, win prob 7/10, verdict Fix Then Submit. Seed asset HIT verified ~423KB. Priority: studio miss/hit console + README refresh.
- 2026-07-29: Audit fixes + product UI. Removed unused Vite `App.css`/default assets. Rewrote root README (frontend live, demo path, routes). Shipped Origin Studio: seed preload, mode mint, Generate asset, Check B2 cache, evidence, timeline, integrity, history. Live Receipt page with verify. Frontend build green.
- 2026-07-29: Demo dry-run + hardening. API path: seed HIT, fresh MISS-GENERATED (~42s, run `5000dd80-…`), second request HIT, verify all pass. Playwright 10/10 desktop+mobile (Chromium mobile viewport). Screenshots in `docs/screenshots/`. Report: `docs/DRY_RUN_REPORT.md`. No product bugs found on seed/HIT path.
- 2026-07-29: UX audit critical fixes. Studio clears proof on mint/mode change; `loadedKey` for captions; no stale HIT/VERIFIED while generating; verifying timeline state; Retry generate; history surfaces `error_type` (backend list_runs); OG tags; GitHub footer link; BrandMark decorative a11y; README screenshots + correct pytest via requirements-dev. Playwright mint-clears-HIT test green. Backend 43 passed.
- 2026-07-29: Frontend safety and production-readiness checkpoint completed after review. Added a strictly read-only `/api/assets/{key}` B2 route so landing, receipts, history, and cache checks cannot generate or spend provider quota; fixed failed-run retry state; removed the vulnerable router dependency; added same-origin SPA serving and runtime OG URLs to the production container; expanded CI to dependency audit plus 16 deterministic desktop/mobile browser tests; refreshed stable real-B2 proof screenshots; backend now has 45 passing tests.
- 2026-07-29: Generation abuse-protection checkpoint completed. Production generation now fails closed without a private bearer access code, the Studio keeps the entered code only in tab session storage, unauthorized requests are rejected before storage/provider work, and layered miss-only quotas enforce 3 generations per client/hour, 10 globally/minute, and 25 globally/day. Public read-only B2 proof, receipts, verification, and reports remain accessible without credentials.
- 2026-07-29: Automatic checkpoint logging added and verified. The tracked checkpoint command now updates memory.md, validates the MystiqueMide Git identity, stages the checkpoint, commits, and pushes as one operation.
- 2026-07-29: In-app Diataxis documentation checkpoint completed. Added 16 searchable, responsive documentation pages with verified API, configuration, security, operations, troubleshooting, FAQ, changelog, and rendered Mermaid diagrams; moved the OpenAPI explorer to /api/docs; all links, production routes, 49 backend tests, and 20 browser tests passed.
- 2026-07-29: Cloudflare deployment-readiness checkpoint completed. Added a Worker with static asset delivery, security headers, edge generation authentication, one named Container, trusted client-IP propagation, required-secret gates, Cloudflare CI, and a deployment runbook. Wrangler typecheck and dry-run passed, the 81 MB non-root image built, 50 backend tests passed, and the image completed a live read-only 423818-byte B2 asset check. Real deployment remains gated by Cloudflare authentication and the Workers Paid Containers entitlement.
- 2026-07-29: UX and microcopy audit checkpoint completed. Fixed skip navigation, shared trust footers, page titles, unknown-route recovery, mobile targets, form metadata, access-code guidance, and Cloudflare route matching. Verified 50 backend tests, 26 Playwright tests across desktop/mobile, frontend lint/build, Cloudflare dry-run, a real read-only B2 HIT, and 9/9 receipt integrity checks. Cloudflare deployment remains blocked because the account does not have the Workers Paid Containers entitlement; no paid plan was started.
- 2026-07-29: Production QA CLI checkpoint completed. Added safe health, doctor, config, auth, API, read-only proof-flow, test, lint, typecheck, build, full QA, deployment, diagnosis, and report commands with JSON/Markdown/JUnit artifacts and CI integration. Added in-app and repository CLI documentation, minimized public health output, verified 53 pytest tests, 26 desktop/mobile browser tests, security lint, typechecks, Cloudflare dry-run, production image build, intentional non-zero failure behavior, real B2 HIT, and 9/9 receipt integrity checks. Cloudflare production remains blocked by the Workers Paid Containers entitlement, and the generation secret remains intentionally unset so the local service fails closed.
- 2026-07-29: Railway deployment-readiness checkpoint completed. Added dynamic PORT support, Railway health and restart configuration, direct-origin CSP and HSTS, and Railway documentation. A Railway-style container passed the full 39-check QA suite, real B2 seed retrieval, and 9/9 receipt integrity checks. Production deployment is blocked because the Railway account trial has expired and project creation requires selecting a paid plan; no Railway service was created and no charge was triggered.
- 2026-07-29: Render deployment configuration checkpoint completed. Added a validated free Docker Blueprint for one Ohio instance, CI-gated deploys, health checks, generated generation authentication, secret placeholders, repository and in-app runbooks, and retained B2 as the durable state store. Render CLI v2.22.0 is authenticated and private GitHub repository access is connected.
- 2026-07-29: Render Ohio deployment diagnostic checkpoint completed. Service srv-d9l5r55g1s2s7385fk40 built and ran Qavelys successfully with B2 and generation authentication configured, but Render's edge returned 404 x-render-routing: no-server for 16 of 30 sampled health requests after propagation time and a restart. Every request reaching the container returned 200, and all GitHub CI workflows passed. User approved deleting only this faulty Render service and recreating it in Virginia.
- 2026-07-29: Render recovery checkpoint completed. Deleted only the faulty Ohio service srv-d9l5r55g1s2s7385fk40 with user approval, changed the validated free-service region to Virginia, and preserved the private GitHub repository, B2 data, and local root-only generation access token.
- 2026-07-29: Render Virginia production deployment checkpoint completed. Replacement service srv-d9l5vv5f1gfc738ospn0 deployed at https://qavelys.onrender.com on one free instance and passed a 30/30 edge availability sample. Public routes, CSP/HSTS, missing and invalid auth rejection, valid-token B2 HIT, the 423818-byte seed with SHA-256 e50c57262c5a365df90a21bd1288f6171b6bc595a13eb7fb20c5d4bea045f444, and 9/9 receipt integrity checks passed. Full production QA passed with zero failures after unit tests were isolated from local production auth settings. The root-only Studio access code is stored at /root/.config/qavelys/render-generation-token.
- 2026-07-29: User authorized the final controlled Render production generation checkpoint: one authenticated unique-key miss, Groq prompt refinement, two NVIDIA candidates, B2 winner/reject/manifest/source/receipt evidence, second-request B2 hit, integrity verification, and a final production QA run.
- 2026-07-29: Controlled Render production generation checkpoint completed for run 9f7a1fb0-03c5-4e37-9976-125545cc83a4. The unique request returned MISS-GENERATED in 29 seconds after Groq refinement and two NVIDIA candidates; candidate_2 became a 1328x800, 473887-byte final PNG, candidate_1 was stored under rejects, all source/manifest/receipt artifacts landed in B2, all 9 integrity checks passed, and the second request returned a byte-identical HIT with SHA-256 ac29e96a117f3b458b3bfdee7968c0e5cd1b169004b87b3a10a36576bd35a9be.
- 2026-07-29: Production validation also found and fixed the standalone integrity checker's use of protected /assets/{key}; it now uses the public non-generating /api/assets/{key} route. The corrected checker passed against the new production run, 50 focused backend tests passed, and the full production QA suite passed with zero failures. Evidence is recorded in docs/PRODUCTION_VALIDATION.md.
- 2026-07-29: Final Render production validation was documented and pushed: live run 9f7a1fb0-03c5-4e37-9976-125545cc83a4 proved authenticated MISS-GENERATED, Groq refinement, two NVIDIA candidates, B2 final/reject/source/manifest/receipt persistence, 9/9 verification, byte-identical HIT, corrected public integrity checking, and zero-failure full production QA.

## Next Steps
- Record the landing → studio miss → hit demo video.
- Complete submission packaging.
- Deploy only with explicit approval.
- Review and apply the proposed `rejects/` lifecycle rule only with explicit approval.
- Document or apply a B2 lifecycle policy for `rejects/` only after explicit approval because it deletes stored objects over time.
