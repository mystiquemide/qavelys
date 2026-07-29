---
title: Storage and verification
slug: storage-verification
section: Explanations
order: 110
purpose: Understand the B2 hierarchy, object metadata, receipt hashes, and tamper checks.
keywords: b2, storage, receipt, hash, verification, manifest
updated: July 29, 2026
---

Backblaze B2 is the mechanism that turns generation into a durable origin. It stores both serving objects and the evidence needed to explain each run.

## Object hierarchy

```text
sources/{run_id}/input.json
sources/{run_id}/rule.json
genblaze/runs/origin/{date}/{run_id}/manifest.json
genblaze/runs/origin/{date}/{run_id}/assets/{asset_id}.{ext}
rejects/{run_id}/{candidate_id}.{ext}
final/{asset_key}
receipts/{run_id}.json
receipts/errors/{run_id}.json
receipts/by-key/{safe_asset_key}.json
```

The Genblaze hierarchy is written by its native `ObjectStorageSink` with a hierarchical key strategy. Qavelys verifies a candidate from B2 before promoting it to `final/`.

## Integrity chain

```mermaid
flowchart LR
  Rule[Rule snapshot hash] --> Receipt[Canonical receipt]
  Input[Input snapshot hash] --> Receipt
  Manifest[Manifest hash] --> Receipt
  Rejects[Reject hashes] --> Receipt
  Final[Final asset hash] --> Receipt
  Receipt --> Meta[Receipt hash in B2 metadata]
  Meta --> FinalMeta[Receipt hash on final object]
```

The receipt hash is stored outside the canonical receipt body to avoid a self-referential hash.

## Verification checks

The verification endpoint confirms:

- the stored receipt body matches its metadata hash
- the requested run ID matches the receipt
- the final object exists and matches its recorded hash
- the final object links back to the receipt
- the Genblaze manifest matches its canonical hash
- each reject matches its recorded hash
- each source snapshot matches its recorded hash

## Retention

No B2 lifecycle rule is applied automatically. A reject-only proposal exists in `ops/proposed-reject-lifecycle.json`, but applying it deletes evidence over time and requires explicit review.

Final objects, receipts, sources, and manifests should remain durable for audit and verification.
