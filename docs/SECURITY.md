# Backend Security Status

Audit date: 2026-07-29

## Passed Checks

- The backend and QA CLI test suites pass from the repository root.
- Bandit reports no findings in `backend/app` or `backend/scripts`.
- `pip check` reports a consistent dependency graph.
- Tracked-file credential pattern scan reports no secrets.
- `.env.local` is ignored by Git.
- Existing B2 run integrity verifies successfully after dependency upgrades.
- Asset keys are restricted by prefix, character set, segment size, and total
  size before any provider or storage request.
- Provider failures return generic public messages and hashed B2 receipts.
- Candidate parsing is bounded by byte size and a 16-million decoded-pixel cap.
- Image prompts are normalized and capped at 780 characters before NVIDIA calls.

## Accepted Dependency Constraint

`genblaze-core==0.3.8` requires `Pillow>=10,<12`. The currently patched Pillow
releases are 12.x, so `Pillow==11.3.0` remains pinned to preserve the required
Genblaze integration. CI ignores only the known Pillow advisory IDs recorded in
the workflow. Any new advisory still fails the dependency audit.

Risk reduction in this service:

- Pillow processes generated provider output, not direct user image uploads.
- Payloads above the rule byte limit are not parsed by the quality gate.
- Decoded images above 16 million pixels are rejected.
- One malformed candidate is rejected without blocking other candidates.

Upgrade Genblaze and Pillow as soon as Genblaze permits Pillow 12 or later.

## Public Deployment Requirements

- Terminate TLS at a trusted reverse proxy.
- Keep B2 and provider keys server-side.
- Put authentication or an allowlist in front of run-history routes if prompts
  may contain private data.
- Replace the process-local generation limiter with a shared limiter before
  running multiple workers.
- Add request and upstream response-size limits at the proxy.
- Keep the B2 bucket private and serve final assets through the origin.
- Do not apply lifecycle or deletion rules without reviewing the exact prefix.
