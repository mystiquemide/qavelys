---
title: Errors and rate limits
slug: errors
section: Reference
order: 80
purpose: Interpret HTTP failures, retry headers, quota scopes, and safe generation failure receipts.
keywords: errors, status, 429, retry, rate limit, failure
updated: July 29, 2026
---

Qavelys uses HTTP status codes and short JSON `detail` messages. Provider error text and secret values are not returned.

## Error catalog

| Status | Route | Meaning | Retry |
| --- | --- | --- | --- |
| `400` | Asset and run routes | Invalid key or run ID | Fix input |
| `401` | Generation | Access code missing | Add bearer code |
| `403` | Generation | Access code rejected | Check or rotate code |
| `404` | Asset and run routes | Rule, stored object, or run not found | Check identifier |
| `422` | Run list | Query validation failed | Fix `limit` |
| `429` | Generation miss | Generation quota reached | Use `Retry-After` |
| `500` | Generation | Invalid server rule configuration | Fix `rules.json` |
| `502` | Asset and run routes | B2 or provider operation failed | Inspect health and receipt |
| `503` | Generation | Required access code is not configured | Configure server secret |

## Rate-limit scopes

A `429` response includes `X-Origin-Rate-Limit-Scope`.

| Scope | Default | Window |
| --- | ---: | --- |
| `client_hour` | 3 | Rolling hour per client address |
| `global_minute` | 10 | Rolling minute for the process |
| `global_day` | 25 | Rolling 24 hours for the process |

Only B2 misses claim a generation slot. Stored-object hits bypass these limits.

```bash
curl -i \
  -H "Authorization: Bearer ${QAVELYS_ACCESS_CODE}" \
  "https://origin.example/assets/product/unique.png"
```

On `429`, wait the number of seconds in `Retry-After`.

## Generation failure receipts

When provider-backed generation fails, the response includes:

```text
X-Origin-Run-Id: <run-id>
X-Origin-Receipt: /api/runs/<run-id>
```

Open that receipt to see the safe failure category and stored source evidence. It omits raw provider errors that could expose credentials or internal request data.

## Retry guidance

- Retry `429` only after `Retry-After`.
- Retry transient `502` responses with bounded exponential backoff.
- Do not automatically retry `400`, `401`, `403`, `404`, or `422`.
- Use the same asset key for a retry. A completed concurrent request may have already stored the final object.
