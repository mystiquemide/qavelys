# Render Production Validation

Date: 2026-07-29  
Service: https://qavelys.onrender.com  
Render service: `srv-d9l5vv5f1gfc738ospn0`

## Result

PASS. A unique production asset request completed the full authenticated
generation path, persisted its evidence in Backblaze B2, passed all nine
integrity checks, and returned a byte-identical B2 hit on the second request.

## Live Run

| Field | Evidence |
|---|---|
| Asset key | `demo/render-production-20260729T204614Z-eb4332ab.png` |
| Run ID | `9f7a1fb0-03c5-4e37-9976-125545cc83a4` |
| First request | `200 MISS-GENERATED` in 29 seconds |
| Second request | `200 HIT` |
| Provider | `nvidia-image` |
| Model | `black-forest-labs/flux.2-klein-4b` |
| Prompt refinement | Groq `llama-3.3-70b-versatile`, status `refined` |
| Winner | `candidate_2`, 1328 x 800 PNG, 473,887 bytes |
| Reject | `candidate_1`, 1328 x 800 PNG, 565,418 bytes |
| Final SHA-256 | `ac29e96a117f3b458b3bfdee7968c0e5cd1b169004b87b3a10a36576bd35a9be` |
| Receipt SHA-256 | `a58b86e1808a3ef0d4c7aabda5477aaf008eac199ad61e5d0106ec90e968647f` |

The first and second response bodies were byte-identical.

## B2 Evidence

```text
final/demo/render-production-20260729T204614Z-eb4332ab.png
rejects/9f7a1fb0-03c5-4e37-9976-125545cc83a4/candidate_1.png
sources/9f7a1fb0-03c5-4e37-9976-125545cc83a4/input.json
sources/9f7a1fb0-03c5-4e37-9976-125545cc83a4/rule.json
genblaze/runs/origin/2026-07-29/9f7a1fb0-03c5-4e37-9976-125545cc83a4/manifest.json
receipts/9f7a1fb0-03c5-4e37-9976-125545cc83a4.json
```

The public verification endpoint passed:

```text
receipt_hash: true
receipt_json: true
run_id: true
final_present: true
final_hash: true
final_receipt_link: true
manifest: true
rejects: true
sources: true
```

## QA

`./bin/qavelys qa full --url https://qavelys.onrender.com --environment production --timeout 300`
passed with zero failures. The run covered production health, fail-closed
generation auth, public read-only B2 proof, receipt verification, dependency
checks, static security analysis, backend tests, frontend lint and type checks,
desktop and mobile browser tests, production builds, Cloudflare dry-run, and
container validation.

The standalone run-integrity checker initially exposed a production-only route
error: it downloaded final assets through protected `/assets/{key}`. It now
uses the non-generating `/api/assets/{key}` route and passes against this run.
