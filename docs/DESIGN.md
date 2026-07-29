# Qavelys Product Design

## Product Identity

Qavelys makes the object pipeline visible without turning the interface into a
generic infrastructure dashboard.

The primary state sequence is:

```text
REQUEST -> B2 MISS -> RULE -> GENBLAZE -> GATE -> B2 STORE -> B2 HIT
```

## Interface Principles

- Put the working origin flow before marketing content.
- Use real object keys, run IDs, hashes, and receipt state.
- Keep headings compact and reserve monospace text for machine evidence.
- Use orange for B2 storage actions, green for verified state, and red only for
  rejection or failure.
- Do not rely on color alone for status.
- Keep motion limited to meaningful request-state transitions.

## Primary Screens

### Landing

Explain the request-to-B2 flow, show a real stored asset, and provide direct
entry to Origin Studio and a verified run.

### Origin Studio

Support unique-key creation, authenticated generation, read-only cache checks,
pipeline state, recent history, and receipt navigation. Changing the key or
mode must clear evidence from the previous request.

### Receipt

Present the final media, cache state, provider and model, winner and rejects,
B2 object paths, receipt hash, and all integrity checks.

### Run Report

Provide a compact server-rendered view that remains usable without the React
client and links directly to stored evidence.

## Content Rules

Use direct state copy:

- `B2 MISS`
- `MISS-GENERATED`
- `B2 HIT`
- `Receipt verified`
- `Rejected: not selected`
- `Stored in final/product/hero.png`

Avoid vague claims, invented metrics, or language that implies unsupported S3
compatibility, subjective image scoring, or cryptographic signatures.

## Responsive and Accessible Behavior

- Keep all controls keyboard reachable with visible focus.
- Use semantic labels for access codes and asset-key inputs.
- Maintain at least 44-pixel touch targets on narrow screens.
- Wrap long keys and hashes without horizontal page overflow.
- Show status through text and structure as well as color.
- Preserve readable evidence layouts at 390 x 844 and common desktop widths.

## Product Media

Repository and product screens must use real Qavelys output and live interface
captures. Do not use stock imagery to represent pipeline results.
