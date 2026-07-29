# SR-71 Landing Rebuild

Strict section-by-section rebuild of `/` against Good Fella + Qavelys design system.
Protocol: never advance a section until MystiqueMide approves the previous one.

## Step 1 — Reference (locked)

- Live reference: https://good-fella.com/
- Product constraints: `docs/FRONTEND_PLAN.md`, `docs/FRONTEND_HANDOFF.md`
- Brand: Qavelys · Generate once. Serve from B2.

## Step 2 — Audit of current landing (2026-07-29)

Do not treat this as approved. Named issues only; fix in ordered sections.

| Section | Status | Issues |
|---|---|---|
| **Global** | Fail SR-71 purity | Entire landing shipped in one gate (sections 2–5 never isolated). No screenshot verification before advance. |
| **Nav / header** | Partial | Wordmark + Studio + health works. Tagline under logo crowds small widths. Header uses soft “bar product chrome” more than open editorial nav. Health pill uses `rounded-full` (Airlock no-list; acceptable if we explicitly keep Good Fella soft pills). |
| **Hero** | Partial | Copy is honest and on-brand. Proof media sits in a **card** (border + chrome chrome + rounded box). SR-71 / Good Fella: open canvas, not nested cards. Empty state centers body text (Airlock: no centered body). Em dash risk avoided. |
| **How it works** | Partial | Open row list is good. Section spacing is fine. No fake charts. Could be tighter to reference grid (12-col, large air). |
| **Proof strip** | Partial | Real seed facts (good). Rows are open (good). Still feels secondary to the hero card instead of primary evidence on canvas. |
| **Footer CTA** | Partial | Solid primary CTA (good). Second link to run report (good). Short. |
| **Motion** | Minor | Whole-hero fade-up is fine; no preloader/ASCII (good). |
| **Data** | Pass | No Unsplash. Seed proof constants + real `/assets` when online. |
| **Em dashes** | Pass | None found in landing copy. |
| **Gradients / blur / shadows** | Pass | None. |

### Priority fixes for rebuild

1. Kill card chrome on hero media; media sits on open canvas.
2. Rebuild **one section at a time** with hard stops.
3. Nav: quieter editorial bar, less product-app chrome on landing.
4. Screenshot / visual check after each section before next.

## Step 3 — Design language (constraints)

| Token | Value |
|---|---|
| Background | `#EEEAE4` |
| Text | `#141314` |
| Muted text | `#696869` |
| Brand / primary action | `#FB460D` |
| Brand soft hover | `#FD8D68` |
| Ok | `#1F7A4C` (verified only) |
| Danger | `#C0392B` (fail only) |
| Border | `rgba(20,19,20,0.12)` hairlines only |
| Type | DM Sans UI; Geist Mono for keys/hashes |
| Labels | `text-xs uppercase tracking-widest` |
| Layout | max ~1600, open canvas, 12-col when split, large vertical air |
| **No-list** | no em dashes · no nested cards · no gradients · no blur · no shadows · no ghost primary CTAs · no Unsplash · no fake metrics · no centered long body copy |

## Step 4 — Section order (hard gates)

| # | Section | Status |
|---|---|---|
| L0 | Blank canvas + shared shell only | done (stripped body) |
| L1 | Nav / header | **approved** |
| L2 | Hero (copy + open proof media) | **approved** |
| L3 | How it works | **approved** |
| L4 | Proof strip | **approved** |
| L5 | Footer CTA | **approved** |
| L6 | Full-page review | **PASS** (see `docs/SR71_LANDING_L6_REVIEW.md`) |

## Global rules (every section)

- No em dashes
- No cards, no gradients, no blur, no shadows
- No Unsplash or stock as media
- Preserve approved sections above; do not rewrite them without permission
- Solid brand primary CTAs only
- Real health + real seed proof facts only

## Approval log

| Section | Decision | Date |
|---|---|---|
| L0 canvas reset | done | 2026-07-29 |
| L1 Nav | approved (incl. brand mark) | 2026-07-29 |
| L2 Hero | approved | 2026-07-29 |
| L3 How it works | approved | 2026-07-29 |
| L4 Proof strip | approved | 2026-07-29 |
| L5 Footer CTA | approved | 2026-07-29 |
| L6 Full-page review | PASS | 2026-07-29 |

### L1 — Good Fella nav forensic (what we matched)

| Good Fella | Qavelys L1 |
|---|---|
| `fixed inset-x-0 top-0`, transparent at top | same |
| Desktop 3-col: Logo \| Menu \| brand CTA | Qavelys \| Menu/Close \| Open studio |
| Mobile 2-col: Logo \| Menu (CTA hidden) | same; CTA in flyout |
| Nav links only in flyout, not in bar | Studio, Verified run, Run report in flyout |
| Menu + Close text swap + 2-line hamburger | same pattern |
| scrollY > 50 → surface bg + horizontal inset | same |
| Section theme swap / scramble | not ported (product scope) |
| Cal booking CTA | maps to Open studio |
