# Qavelys Architecture

## Scope

Qavelys is an HTTP generative media origin backed by Backblaze B2. It is not a
complete signed S3 proxy.

```mermaid
flowchart LR
    Client[Application or Studio] --> API[FastAPI origin]
    API --> Lookup{final/key in B2?}
    Lookup -->|HIT| Serve[Serve stored media]
    Lookup -->|MISS| Auth[Auth, quotas, key lock]
    Auth --> Rules[rules.json]
    Rules --> Groq[Groq prompt refinement]
    Groq --> Genblaze[Genblaze pipeline]
    Genblaze --> Nvidia[NVIDIA NIM]
    Nvidia --> Gate[Deterministic quality gate]
    Gate --> Writes[B2 artifact writes]
    Writes --> Verify[Receipt verification]
    Verify --> Serve
```

## Components

| Component | Responsibility | Technology |
|---|---|---|
| Origin API | Request validation, miss/hit flow, auth, quotas, responses | FastAPI |
| Storage adapter | B2 `HEAD`, `GET`, `PUT`, metadata, and listing | `boto3` |
| Rule engine | Maps allowed keys to generation intent | JSON rules |
| Prompt refiner | Bounded prompt refinement with fallback | Groq SDK |
| Generation pipeline | Candidate generation and manifest output | Genblaze |
| Image provider | Generates image candidates | NVIDIA NIM |
| Quality gate | Validates media and selects one candidate | Pillow and deterministic checks |
| Run store | Persists completed and failed state | B2 receipts |
| Origin Studio | Generation, cache inspection, history, and receipts | React and TypeScript |
| QA CLI | Local and production release verification | Python |

## Request Sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant Q as Qavelys
    participant B as Backblaze B2
    participant G as Groq
    participant P as Genblaze and NVIDIA

    C->>Q: GET /assets/{key}
    Q->>B: HEAD final/{key}
    alt object exists
        B-->>Q: object metadata
        Q->>B: GET final/{key}
        Q-->>C: 200 HIT
    else object missing
        Q->>Q: authenticate, quota, lock, rules
        Q->>G: refine bounded prompt
        G-->>Q: refined prompt or fallback
        Q->>P: generate candidates
        P-->>B: native Genblaze assets and manifest
        Q->>B: read and validate candidates
        Q->>B: write sources, reject, final, receipt
        Q-->>C: 200 MISS-GENERATED
    end
```

## B2 Object Layout

```text
sources/{run_id}/input.json
sources/{run_id}/rule.json
final/{asset_key}
rejects/{run_id}/{candidate_id}.{ext}
receipts/{run_id}.json
receipts/by-key/{safe_asset_key}.json
receipts/errors/{run_id}.json
genblaze/runs/origin/{date}/{run_id}/manifest.json
genblaze/runs/origin/{date}/{run_id}/assets/{asset_id}.{ext}
```

Genblaze writes its hierarchy through `ObjectStorageSink` with
`KeyStrategy.HIERARCHICAL`. Qavelys reads candidates back from B2, verifies
their hashes and media properties, then promotes the selected candidate to
`final/{asset_key}`.

## Receipt Contract

A completed receipt links:

- requested asset key and matched rule hash
- original and refined prompt provenance
- Groq and image provider metadata
- Genblaze manifest key and canonical hash
- final B2 key and asset SHA-256
- rejected candidate keys, hashes, and decisions
- source-record keys and hashes

The receipt SHA-256 is stored in B2 object metadata and on the final object,
outside the canonical body, which avoids a self-referential hash.

`GET /api/verify/{run_id}` recomputes nine checks:

1. Receipt metadata hash
2. Receipt JSON validity
3. Run ID consistency
4. Final object presence
5. Final object hash
6. Final-to-receipt link
7. Genblaze manifest hash
8. Reject hashes
9. Source hashes

## API Boundaries

| Endpoint | Access | Behavior |
|---|---|---|
| `/assets/{key}` | Bearer code when auth is enabled | Return B2 hit or generate on miss |
| `/api/assets/{key}` | Public read-only | Return stored media, never generate |
| `/api/runs` | Public read-only | List B2-backed receipt summaries |
| `/api/runs/{run_id}` | Public read-only | Return canonical receipt |
| `/api/verify/{run_id}` | Public read-only | Recompute artifact integrity |
| `/reports/{run_id}` | Public read-only | Render a human-readable report |
| `/health` | Public read-only | Return minimal service readiness |

The legacy `/judge/{run_id}` path redirects to `/reports/{run_id}` for existing
links.

## Concurrency and Quotas

- A normalized key has one active in-process lock.
- Concurrent requests for the same missing key wait for the active run and then
  return the stored object as `HIT`.
- Idle locks are removed from the registry.
- Per-client hourly, global minute, and global daily quotas apply only to B2
  misses.
- B2 hits bypass generation quotas.

Locks and counters are process-local. Horizontal scaling requires a distributed
lock and shared quota store.

## Trust Boundaries

- B2 and provider credentials stay in the server environment.
- Generation fails closed in production when bearer authentication is missing.
- Asset keys are restricted by prefix, character set, segment size, and total
  size before storage or provider work.
- Provider errors are reduced to safe error types before public responses and
  receipts.
- Candidate byte size and decoded dimensions are bounded before processing.
- The B2 bucket remains private and final media is served through Qavelys.
- Public receipts include prompt provenance and must not receive confidential
  input.

## Deployment

The production Docker image builds the frontend, installs the Python service,
runs as an unprivileged user, and serves the SPA and API from one origin.
Backblaze B2 holds durable state, so the service needs no attached disk or
application database.

See [Deployment](DEPLOYMENT.md) and [Backend Runbook](BACKEND_RUNBOOK.md).
