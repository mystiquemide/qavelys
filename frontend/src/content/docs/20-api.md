---
title: HTTP API
slug: api
section: Reference
order: 60
purpose: Integrate every Qavelys HTTP route, response header, parameter, and error contract.
keywords: api, endpoint, curl, openapi, headers, response
updated: July 29, 2026
---

Qavelys exposes a REST-style HTTP API. All current operations use `GET`. There is no official SDK.

Use the same origin as the web application. The OpenAPI document is available at `/openapi.json`, and the interactive FastAPI explorer is at `/api/docs`.

## Generate or read an asset

`GET /assets/{key}`

Checks `final/{key}` in B2. A hit returns stored media. A miss authenticates, applies quotas, generates candidates, promotes a winner, and returns it.

```bash
curl --fail-with-body \
  -H "Authorization: Bearer ${QAVELYS_ACCESS_CODE}" \
  -D - \
  "https://origin.example/assets/demo/example.png"
```

| Input | Required | Description |
| --- | --- | --- |
| Path `key` | Yes | Allowlisted media key, up to 512 bytes |
| `Authorization` | Public deployment | `Bearer <access-code>` |

Success returns media bytes with `X-Origin-Cache`, `X-Origin-Asset-SHA256`, and, after generation, run, provider, model, manifest, winner, reject, and receipt headers.

Errors: `400` invalid key, `401` missing code, `403` rejected code, `404` no rule, `429` quota, `502` storage or generation failure, `503` auth not configured.

## Read a stored asset

`GET /api/assets/{key}`

Reads B2 without generating. No authentication is required.

```bash
curl --fail-with-body -D - \
  "https://origin.example/api/assets/demo/example.png"
```

Success returns media bytes with `X-Origin-Read-Only: true`. A missing final object returns `404`.

## List recent runs

`GET /api/runs?limit=20`

Lists success and failure receipt summaries directly from B2.

```bash
curl --fail-with-body \
  "https://origin.example/api/runs?limit=20"
```

`limit` is an integer from `1` through `100`. Invalid values return `422`.

## Read a receipt

`GET /api/runs/{run_id}`

Returns the canonical success or failure receipt.

```bash
curl --fail-with-body \
  "https://origin.example/api/runs/3a6e355e-84ee-4049-9a51-96962a5b11b7"
```

Malformed IDs return `400`. Unknown IDs return `404`.

## Verify a run

`GET /api/verify/{run_id}`

Recomputes receipt and artifact integrity from B2.

```bash
curl --fail-with-body \
  "https://origin.example/api/verify/3a6e355e-84ee-4049-9a51-96962a5b11b7"
```

Check the top-level `verified` boolean and each named check. HTTP `200` means the verification operation ran, not that every integrity check passed.

## Open a run report

`GET /judge/{run_id}`

Returns server-rendered HTML with the asset, provider evidence, B2 paths, hashes, and verification state.

## Check service health

`GET /health`

Returns service status, configuration presence flags, generation quotas, and
authentication readiness. Secret values, bucket names, endpoints, model names,
rules paths, and public-origin configuration are never returned.

## Client examples

These examples call the read-only receipt route. Replace the run ID and base URL.

### JavaScript

```javascript
const response = await fetch(`${baseUrl}/api/runs/${runId}`);
if (!response.ok) throw new Error(`Qavelys returned ${response.status}`);
const receipt = await response.json();
```

### TypeScript

```typescript
const response = await fetch(`${baseUrl}/api/verify/${runId}`);
const result: { verified: boolean } = await response.json();
if (!response.ok || !result.verified) throw new Error("Run verification failed");
```

### Python

```python
import httpx

response = httpx.get(f"{base_url}/api/runs/{run_id}", timeout=30)
response.raise_for_status()
receipt = response.json()
```

### Go

```go
response, err := http.Get(baseURL + "/api/runs/" + runID)
if err != nil { log.Fatal(err) }
defer response.Body.Close()
if response.StatusCode != http.StatusOK { log.Fatal(response.Status) }
```

### Rust

```rust
let receipt = reqwest::get(format!("{base_url}/api/runs/{run_id}"))
    .await?
    .error_for_status()?
    .json::<serde_json::Value>()
    .await?;
```

### Java

```java
var request = HttpRequest.newBuilder(URI.create(baseUrl + "/api/runs/" + runId)).GET().build();
var response = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
if (response.statusCode() != 200) throw new IOException(response.body());
```

### C#

```csharp
using var client = new HttpClient();
using var response = await client.GetAsync($"{baseUrl}/api/runs/{runId}");
response.EnsureSuccessStatusCode();
var receipt = await response.Content.ReadAsStringAsync();
```

## Caching

Asset responses currently send `Cache-Control: no-store` so the demo visibly proves B2 hit behavior instead of a browser cache hit. Add edge caching only after preserving the evidence headers and invalidation behavior.
