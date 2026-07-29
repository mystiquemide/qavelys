# Qavelys Product Requirements

## Product

Qavelys is a generative media origin for applications that address assets by
key. Existing objects are served from Backblaze B2. Missing objects enter a
controlled generation pipeline, pass deterministic validation, and are written
to B2 with their source records, rejects, manifest, and canonical receipt.

## Problem

Generated media often moves through an untracked manual workflow: prompt,
generate, download, upload, rename, and update a link. This creates duplicate
work, uncertain lineage, inconsistent validation, and weak failure evidence.

Qavelys turns the requested object key into the workflow boundary. Applications
keep using predictable media URLs while the origin handles generation and
durable storage.

## Users

- Developers maintaining content-heavy sites, stores, documentation, or
  learning platforms
- Product teams that need repeatable media generation without a separate asset
  management system
- Platform engineers who need provider provenance, rejected-output retention,
  and integrity checks

## Requirements

### Object Resolution

- Accept allowlisted media keys through `/assets/{key}`.
- Return stored B2 objects without invoking providers.
- Authenticate and rate-limit generation when a final object is missing.
- Prevent concurrent requests for the same missing key from spawning duplicate
  generation runs.

### Generation

- Resolve generation intent from `rules.json`.
- Refine prompts within provider boundaries.
- Generate one or more candidates through Genblaze.
- Reject malformed or out-of-policy media without blocking valid candidates.
- Promote one passing candidate to the final object key.

### Evidence

- Store original input and matched rule source records.
- Store non-selected candidates under a separate reject prefix.
- Preserve the Genblaze manifest.
- Write a canonical receipt that links every artifact and hash.
- Recompute receipt, source, manifest, reject, and final-object integrity.

### Security

- Keep B2 and provider credentials server-side.
- Fail closed when production generation authentication is missing.
- Restrict key characters, segment sizes, total length, and allowed prefixes.
- Return secret-safe provider errors with a verifiable failure receipt.
- Apply client and global quotas only to generation misses.

## Success Criteria

- The first unique request returns `MISS-GENERATED`.
- The repeated request returns `HIT` with byte-identical media.
- A completed run includes a final object, at least one source record, a
  Genblaze manifest, and a canonical receipt.
- Multi-candidate runs retain non-selected candidates with decision metadata.
- `/api/verify/{run_id}` passes every integrity check for an untampered run.
- Tampering with any covered artifact causes its matching verification check
  to fail.

## Non-Goals

- Complete S3 protocol and signature compatibility
- Subjective visual quality scoring
- Multi-tenant identity, billing, or role management
- Distributed quota and lock coordination
- A full creative editor or digital asset management suite

## Current Constraints

- Completed state is durable in B2, while quotas and active-key locks are
  process-local.
- Public receipts include prompt provenance.
- The B2 bucket remains private and media is served through Qavelys.
- Reject lifecycle policies require explicit review because they delete stored
  objects over time.
