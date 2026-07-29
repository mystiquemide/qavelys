---
title: Configuration reference
slug: configuration
section: Reference
order: 70
purpose: Configure every supported Qavelys environment variable without exposing secret values.
keywords: configuration, environment, variables, b2, groq, nvidia, limits
updated: July 29, 2026
---

Qavelys loads `.env.local`, then `.env`, when running from the repository. Deployment platforms should use their encrypted secret store.

## Backblaze B2

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `BACKBLAZE_B2_ENDPOINT` | Yes | Empty | S3-compatible HTTPS endpoint |
| `BACKBLAZE_B2_REGION` | Yes | Empty | Region such as `us-east-005` |
| `BACKBLAZE_B2_BUCKET` | Yes | Empty | Private bucket name |
| `BACKBLAZE_B2_KEY_ID` | Yes | Empty | Application key ID |
| `BACKBLAZE_B2_APPLICATION_KEY` | Yes | Empty | Application key secret |

Use a bucket-scoped key when possible. The application needs read, write, list, and delete capabilities for its managed prefixes.

## Origin service

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `ORIGIN_PUBLIC_BASE_URL` | Deployment | `http://localhost:8000` | Absolute public URL used in reports |
| `ORIGIN_ALLOWED_PREFIXES` | No | `product/,demo/,social/` | Comma-separated request prefixes |
| `ORIGIN_RULES_PATH` | No | `./rules.json` | Generation rule file |
| `ORIGIN_REQUIRE_GENERATION_AUTH` | Public deployments | `false` | Require a bearer code |
| `ORIGIN_TRUSTED_CLIENT_IP_HEADER` | Trusted proxy only | Empty | Proxy-overwritten client IP header |
| `ORIGIN_GENERATION_TOKEN` | When auth required | Empty | Shared generation access code |
| `ORIGIN_MAX_GENERATIONS_PER_MINUTE` | No | `10` | Global one-minute miss cap |
| `ORIGIN_MAX_GENERATIONS_PER_CLIENT_PER_HOUR` | No | `3` | Per-client one-hour miss cap |
| `ORIGIN_MAX_GENERATIONS_PER_DAY` | No | `25` | Global 24-hour miss cap |

All limits must be positive integers. Counters are process-local and use rolling windows.

## Generation providers

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GENBLAZE_PROVIDER_MODE` | Yes | `live` | Provider mode |
| `GENBLAZE_DEFAULT_IMAGE_PROVIDER` | Yes | `nvidia` | Genblaze adapter |
| `GENBLAZE_IMAGE_MODEL` | Yes | `black-forest-labs/flux.2-klein-4b` | NVIDIA image model |
| `GENBLAZE_TIMEOUT_SECONDS` | No | `300` | Generation timeout |
| `NVIDIA_API_KEY` | Yes | Empty | NVIDIA NIM credential |
| `GROQ_API_KEY` | Yes when refinement enabled | Empty | Groq credential |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Prompt-refinement model |
| `GROQ_PROMPT_REFINEMENT_ENABLED` | No | `true` | Enable bounded refinement |
| `GROQ_TIMEOUT_SECONDS` | No | `10` | Refinement timeout |

Groq failure does not stop generation. Qavelys records a safe fallback status and uses the original rule prompt.

## Quality gate

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `QUALITY_GATE_ENABLE_MODEL_CHECK` | No | `false` | Reserved optional model check |
| `QUALITY_GATE_MIN_WIDTH` | No | `1024` | Minimum accepted width |
| `QUALITY_GATE_MIN_HEIGHT` | No | `576` | Minimum accepted height |
| `QUALITY_GATE_MAX_BYTES` | No | `5000000` | Maximum decoded asset bytes |

Rule-specific quality values in `rules.json` control each matched asset class.

## Validate configuration

```bash
curl -fsS http://127.0.0.1:8000/health
```

The health response reports presence flags and non-secret settings. It never returns B2, NVIDIA, Groq, or generation token values.
