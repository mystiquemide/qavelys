# Architecture: Generative S3 Origin

## 1. Locked V1 Scope

Generative S3 Origin V1 is a public origin endpoint backed by Backblaze B2, not a full signed S3 proxy.

Core flow:

1. Browser requests `/assets/{key}`.
2. Backend normalizes and validates `{key}`.
3. Backend checks B2 for `final/{key}`.
4. If found, backend serves or redirects to the B2-backed object and records a cache hit.
5. If missing, backend resolves a generation rule from `rules.json`.
6. Backend starts one idempotent run for that key.
7. Groq refines the rule prompt, with a bounded fallback to the original prompt.
8. Genblaze generates candidates with NVIDIA NIM.
9. Quality gate promotes one candidate and rejects the rest.
10. Backend writes source records and all generation artifacts to B2.
11. `/api/verify/{run_id}` verifies the stored proof.

Full S3 signature compatibility is stretch only. The hackathon score comes from B2 orchestration, Genblaze usage, production proof, and a clear demo.

## 2. System Components

| Component | Responsibility | V1 Technology |
|---|---|---|
| Origin API | Handles `/assets/{key}`, miss/hit logic, response shaping | FastAPI |
| B2 Storage Adapter | B2 S3-compatible `HEAD`, `GET`, `PUT`, metadata, listing | `boto3` S3 client |
| Rule Engine | Maps requested key to generation intent | JSON rules file |
| Prompt Refiner | Refines image prompts and falls back without blocking generation | Groq SDK |
| Run Store | Tracks active/completed runs without a DB | B2 receipts plus in-memory locks |
| Genblaze Pipeline Adapter | Runs media generation workflow | Genblaze Python SDK |
| Quality Gate | Scores candidates and selects final output | Deterministic checks plus optional model check |
| Judge Proof API | Shows independent proof for a run | FastAPI HTML/JSON |
| Demo UI | Broken-to-generated site and proof rail | Static HTML or lightweight React |

## 3. Request Flow

```text
GET /assets/product/hero.png
  |
  v
normalize key
  |
  v
B2 HEAD final/product/hero.png
  |
  +-- HIT --> return final object + X-Origin-Cache: HIT
  |
  +-- MISS
        |
        v
      rules.json lookup
        |
        v
      acquire key lock
        |
        v
      Groq refine prompt
        |
        v
      Genblaze generate candidates
        |
        v
      quality gate
        |
        v
      B2 PUT sources/final/rejects/manifests/receipts
        |
        v
      return generated final object + X-Origin-Cache: MISS-GENERATED
```

## 4. B2 Object Layout

```text
sources/{run_id}/input.json
sources/{run_id}/rule.json
final/{asset_key}
rejects/{run_id}/{candidate_id}.{ext}
manifests/{run_id}/manifest.json
receipts/{run_id}.json
receipts/by-key/{safe_asset_key}.json
receipts/errors/{run_id}.json
genblaze/runs/origin/{date}/{run_id}/manifest.json
genblaze/runs/origin/{date}/{run_id}/assets/{asset_id}.{ext}
```

The `genblaze/` hierarchy is written by Genblaze's native
`ObjectStorageSink` using `KeyStrategy.HIERARCHICAL`. The origin then reads
the hash-verified candidate from B2 and promotes a copy to `final/{asset_key}`.

Required metadata on final objects:

| Metadata Key | Value |
|---|---|
| `x-amz-meta-run-id` | Origin run id |
| `x-amz-meta-asset-key` | Original requested key |
| `x-amz-meta-receipt-sha256` | SHA-256 of receipt JSON |
| `x-amz-meta-asset-sha256` | SHA-256 of final asset bytes |
| `x-amz-meta-rule-sha256` | SHA-256 of matched rule |
| `x-amz-meta-origin-status` | `final` |
| `x-amz-meta-genblaze-provider` | Genblaze provider adapter |
| `x-amz-meta-genblaze-model` | Provider model slug |
| `x-amz-meta-genblaze-manifest-key` | Native Genblaze B2 manifest key |
| `x-amz-meta-genblaze-manifest-sha256` | Canonical Genblaze manifest hash |
| `x-amz-meta-prompt-provider` | `groq` when refinement was attempted |
| `x-amz-meta-prompt-model` | Groq model slug |
| `x-amz-meta-prompt-refinement-status` | `refined`, `fallback`, or `disabled` |

## 5. Rule Schema

```json
{
  "rules": [
    {
      "id": "product-hero",
      "match": "product/*.png",
      "media_type": "image/png",
      "prompt_template": "Create a clean product hero image for {key}. Style: crisp studio lighting, practical ecommerce composition.",
      "providers": ["nvidia"],
      "candidate_count": 2,
      "quality": {
        "min_width": 1024,
        "min_height": 576,
        "max_bytes": 5000000,
        "required_format": "png"
      }
    }
  ]
}
```

V1 uses anchored glob matching with `*`, `**`, and `?`. A single `*` never
crosses a path separator. Regex matching and character-class globs are not
needed before submission.

Asset keys are accepted only when every path segment is explicit and the key
starts with an allowlisted prefix. Absolute paths, empty segments, `.`, `..`,
backslashes, null bytes, and control characters are rejected rather than
rewritten.

## 6. Receipt Schema

```json
{
  "schema_version": "1.0",
  "run_id": "run_20260729_abc123",
  "asset_key": "product/hero.png",
  "status": "completed",
  "rule": {
    "id": "product-hero",
    "sha256": "...",
    "prompt": "Original rendered rule prompt"
  },
  "prompt_refinement": {
    "provider": "groq",
    "model": "llama-3.3-70b-versatile",
    "status": "refined",
    "original_prompt": "...",
    "generation_prompt": "...",
    "request_id": "...",
    "prompt_tokens": 100,
    "completion_tokens": 80,
    "error_type": ""
  },
  "genblaze": {
    "provider": "nvidia-image",
    "model": "black-forest-labs/flux.2-klein-4b",
    "manifest_key": "genblaze/runs/origin/2026-07-29/run_.../manifest.json",
    "manifest_sha256": "..."
  },
  "b2": {
    "sources": [
      {"key": "sources/run_20260729_abc123/input.json", "sha256": "..."},
      {"key": "sources/run_20260729_abc123/rule.json", "sha256": "..."}
    ],
    "final_key": "final/product/hero.png",
    "rejects": [
      {"key": "rejects/run_20260729_abc123/candidate_1.png", "sha256": "..."}
    ],
    "receipt_key": "receipts/run_20260729_abc123.json"
  },
  "quality_gate": {
    "winner_candidate_id": "candidate_2",
    "rejected": [
      {
        "candidate_id": "candidate_1",
        "reasons": ["not_selected"]
      }
    ]
  },
  "hashes": {
    "asset_sha256": "..."
  }
}
```

The receipt SHA-256 is stored outside the canonical receipt body in B2 object
metadata and on the final object. This avoids a self-referential hash.

## 7. API Contract

| Endpoint | Method | Purpose |
|---|---|---|
| `/assets/{key:path}` | `GET` | Serve existing B2 final object or generate on miss |
| `/api/runs?limit=20` | `GET` | List recent success and failure receipts from B2 |
| `/api/runs/{run_id}` | `GET` | Return receipt JSON |
| `/api/verify/{run_id}` | `GET` | Recompute and verify receipt/object hashes |
| `/judge/{run_id}` | `GET` | Human-readable proof page |
| `/health` | `GET` | Env and dependency status without secrets |

Response headers for `/assets/{key}`:

| Header | Values |
|---|---|
| `X-Origin-Cache` | `HIT`, `MISS-GENERATED`, `PENDING`, `ERROR` |
| `X-Origin-Run-Id` | run id |
| `X-Origin-Receipt` | `/judge/{run_id}` |
| `Cache-Control` | `no-store` during demo to avoid browser-cache confusion |

## 8. Idempotency and Concurrency

- Normalize each requested key into one lock key.
- Only one active generation run may exist per normalized key.
- Concurrent duplicate requests return `PENDING` or wait for the active run, depending on implementation cost.
- `receipts/by-key/{safe_asset_key}.json` points to the latest finalized run.
- Second request must hit B2 final object and must not start Genblaze.

## 9. Security and Abuse Boundaries

- Deny keys containing unsupported characters, `..`, null bytes, backslashes,
  absolute paths, control characters, segments over 128 bytes, or total keys
  over 512 bytes.
- Restrict V1 generation to allowlisted key prefixes.
- Never expose B2 write credentials to the browser.
- Add request limit for demo deployment.
- Store provider errors in receipts without leaking secrets.
- Hash failure receipts and expose their safe run IDs through response headers.
- Send `nosniff`, frame-denial, referrer, and browser-permission headers.
- Keep `/health` secret-safe.

## 10. Testing Strategy

Required tests:

- Missing key triggers generation.
- Existing key returns `HIT`.
- Duplicate concurrent requests do not create two finalized runs.
- Bad key returns 400.
- Missing rule returns clear 404/422.
- Failed provider writes error receipt.
- Verify fails if final object hash changes.
- Receipt includes B2 final, manifest, reject, and source paths.

## 11. Deployment Shape

V1 can run as a single FastAPI service serving:

- API routes.
- Demo static page.
- Judge proof HTML.

Frontend can remain static unless a richer proof rail is needed. Deployment target should be chosen after API keys are checked and build environment is known.

## 12. Architecture Risks

| Risk | Mitigation |
|---|---|
| Full S3 proxy scope creep | Keep `/assets/{key}` as V1 |
| Genblaze setup issues | Inspect installed SDK and examples before code |
| Provider key delay | Build adapter with deterministic local fixture only until keys arrive |
| B2 permissions issue | Check bucket and app key before build |
| Browser cache confuses demo | Use `Cache-Control: no-store` and server-side hit logs |
