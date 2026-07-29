---
title: Write generation rules
slug: rules
section: How-to guides
order: 40
purpose: Match asset keys to prompts, providers, candidate counts, and deterministic quality requirements.
keywords: rules, json, glob, prompt, quality, candidate
updated: July 29, 2026
---

Generation rules live in `rules.json`. The first matching rule controls a missing asset request.

## Rule shape

```json
{
  "id": "product-hero",
  "match": "product/*.png",
  "media_type": "image/png",
  "prompt_template": "Create a clean product hero image for {key}.",
  "providers": ["nvidia"],
  "candidate_count": 2,
  "quality": {
    "min_width": 1024,
    "min_height": 576,
    "max_bytes": 5000000,
    "required_format": "png"
  }
}
```

## Match keys

- `*` matches within one path segment.
- `**` can cross path separators.
- `?` matches one character.
- Matching is anchored to the full key.

The key must also start with a prefix from `ORIGIN_ALLOWED_PREFIXES`.

## Use prompt variables

`{key}` expands to the normalized asset key. The rendered rule prompt is saved as source evidence before Groq refinement.

Keep prompts below provider limits. Qavelys normalizes whitespace and caps refined prompts at the NVIDIA boundary.

## Choose candidate count

Qavelys generates the configured number of candidates. Every candidate is validated. One passing candidate is promoted, and non-winners are stored under `rejects/{run_id}/`.

More candidates improve choice but increase generation cost and runtime. Use two for the demo unless a rule has a measured reason to use more.

## Validate changes

```bash
.venv/bin/python -m pytest backend/tests/test_rules.py -q
```

Then request a new unique key. Existing final objects remain B2 hits even if their original rule changes.

## Avoid these mistakes

- Do not overlap broad rules before narrow rules.
- Do not add a prefix without also updating `ORIGIN_ALLOWED_PREFIXES`.
- Do not label JPEG output as PNG.
- Do not place secrets in prompts. Prompts are retained in receipts.
