# Tasks: Generative S3 Origin

## Critical Path

1. Lock Phase 2 docs and env contract.
2. Check API keys and SDK availability.
3. Build backend origin layer first.
4. Build B2 storage adapter.
5. Build rule engine.
6. Build Genblaze pipeline adapter.
7. Build quality gate.
8. Build receipt and verification logic.
9. Build demo page and judge proof page.
10. Test, record, polish, submit.

## Task List

### Task 1: API Key and Tool Check

Dependencies: Phase 2 approval.

Deliverables:

- Confirm `BACKBLAZE_B2_ENDPOINT`, bucket, key id, application key.
- Confirm Genblaze install path and provider keys.
- Confirm Python, ffmpeg/ImageMagick if needed.

Exit criterion:

- Secret-safe status report says which live integrations are ready.

### Task 2: Backend Project Foundation

Dependencies: Task 1.

Deliverables:

- FastAPI app.
- `/health`.
- Config loader.
- Secret-safe startup validation.
- Test harness.

Exit criterion:

- `curl /health` returns configured dependency statuses.

### Task 3: B2 Storage Adapter

Dependencies: Task 2.

Deliverables:

- `head_object`.
- `get_object`.
- `put_object`.
- `list_prefix`.
- metadata support.

Exit criterion:

- Test writes fixture object, reads it, verifies hash, deletes only if using disposable test prefix.

### Task 4: Rule Engine

Dependencies: Task 2.

Deliverables:

- `rules.json` schema.
- Glob key matching.
- Prompt rendering.
- Rule hash.
- Bad key normalization.

Exit criterion:

- Tests pass for match, no match, bad path, hash stability.

### Task 5: Origin Miss/Hit Endpoint

Dependencies: Tasks 3 and 4.

Deliverables:

- `/assets/{key}`.
- B2 hit path.
- Miss path returns generated fixture until Genblaze adapter is ready.
- `X-Origin-Cache` headers.

Exit criterion:

- First request returns `MISS-GENERATED`, second request returns `HIT`.

### Task 6: Genblaze Pipeline Adapter

Dependencies: Task 5.

Deliverables:

- Real Genblaze generation for image candidate.
- Provider/model metadata capture.
- Manifest capture or equivalent receipt.
- Error receipt on provider failure.

Exit criterion:

- One live run produces an image candidate and stores manifest metadata.

### Task 7: Quality Gate

Dependencies: Task 6.

Deliverables:

- Candidate dimension check.
- Byte-size check.
- Format check.
- Optional prompt/model scoring if provider available.
- Reject storage.
- Winner promotion.

Exit criterion:

- At least one test creates a rejected candidate and a final candidate.

### Task 8: Receipt and Verification

Dependencies: Tasks 6 and 7.

Deliverables:

- Receipt JSON schema.
- Final object SHA-256.
- Receipt SHA-256.
- `/api/runs/{run_id}`.
- `/api/verify/{run_id}`.

Exit criterion:

- Tampered object fails verification.

### Task 9: Judge Proof Page

Dependencies: Task 8.

Deliverables:

- `/judge/{run_id}` HTML page.
- Final asset preview.
- B2 paths.
- Genblaze providers/models.
- Quality gate decision.
- Copyable curl command.

Exit criterion:

- Judge page verifies one real run in under 20 seconds.

### Task 10: Demo Page

Dependencies: Task 9.

Deliverables:

- Broken media page.
- Asset requests to `/assets/{key}`.
- Proof rail.
- Cache hit/miss state.

Exit criterion:

- Recorded local flow: broken -> generated -> B2 hit.

### Task 11: Tests and Audit

Dependencies: Tasks 1-10.

Deliverables:

- Unit tests.
- Endpoint tests.
- Security checks for bad keys and missing rules.
- Backend self-audit against actual SDK usage.

Exit criterion:

- Test suite passes and documented curl checks pass.

### Task 12: README and Submission Assets

Dependencies: Task 11.

Deliverables:

- README.
- Architecture diagram.
- Screenshots.
- Demo script.
- Submission text draft.

Exit criterion:

- User previews all submission-facing content before push/submission.

### Task 13: Demo Video

Dependencies: Task 12.

Deliverables:

- Under 3-minute demo video.
- Thumbnail.
- Link verification.

Exit criterion:

- Video plays, audio readable, no dead time.

## Day-by-Day Plan

| Date | Objective | Exit Criterion |
|---|---|---|
| 2026-07-29 | Lock docs, API contract, env contract | Phase 2 approved |
| 2026-07-30 | Build backend foundation, B2 adapter, miss/hit fixture | First request miss, second request hit |
| 2026-07-31 | Wire Genblaze and quality gate | One real generated final, one reject, one receipt |
| 2026-08-01 | Build judge proof and demo UI | `/judge/{run_id}` proves B2 and Genblaze path |
| 2026-08-02 | Tests, README, screenshots, deployment preview | Full preview passes |
| 2026-08-03 | Final video, submission polish, submit before 5 PM EDT | All links verified and submitted |

## Demo Script

1. Show demo site with broken media assets.
2. Show `rules.json`.
3. Reload page.
4. Show B2 miss log.
5. Show Genblaze run.
6. Show quality gate reject and promotion.
7. Show B2 object tree.
8. Reload page again.
9. Show B2 hit.
10. Open `/judge/{run_id}`.

## Build Rules

- Backend first, frontend last.
- One endpoint test at a time.
- Do not claim a task is done without curl or test proof.
- Do not deploy without explicit approval.
- Do not push without explicit approval.
- Do not publish submission-facing content without user approval.
