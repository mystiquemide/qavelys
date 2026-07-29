# Qavelys Frontend Plan

Single source of truth for frontend design, screens, motion, and build gates.
Derived from: `FRONTEND_HANDOFF.md`, `DESIGN.md`, `PRD.md`, Good Fella forensic
teardown, SR-71 method, and a page-planning product audit.

**Status:** plan only. No frontend code until explicit approval.

---

## 0. Direct answers

### Do we need Unsplash images?

**No — not for MVP. Do not use Unsplash as product media.**

| Use | Verdict | Why |
|---|---|---|
| Result / asset stage | **Forbidden** | Results must be real B2 / `/assets/{key}` bytes only |
| Mode mood photos (Product / Lifestyle / Social) | **Cut** | Reads as placeholder; conflicts with “no mock / no placeholders” |
| Empty-slot decoration | **Cut** | Empty slots should look empty, then fill with real generated media |
| Marketing hero stock | **Cut** | Landing may use real B2 proof media or pure UI chrome — not stock |
| Optional later polish | **Maybe** | Tiny mode icons only if pure UI feels too bare — not HQ photos |

**What fills the media stage instead**

1. Studio first paint: verified run `3a6e355e-84ee-4049-9a51-96962a5b11b7` (real B2 asset).
2. After Generate: live blob from `GET /assets/{key}`.
3. After Check cache: same key again; show real `HIT`.
4. Empty before any load: honest empty frame + short copy, not stock photography.

### Which screens do we need?

**Build landing → product studio → receipt → history. Landing is the entry; studio is the core product.**

| Screen | Needed? | Why |
|---|---|---|
| Landing `/` | **Yes — must** | Entry story, brand, one-glance thesis, CTA into product |
| Origin Studio `/studio` | **Yes — must** | Live miss → generate → store → hit console |
| Receipt focus `/runs/:runId` | **Yes — must** | Lineage / verify for judges without leaving the product |
| History strip or drawer | **Yes — should** | Real completed + failed runs from API |
| Health indicator (top bar) | **Yes — must** | Backend readiness; not a full page |
| Backend `/judge/{run_id}` | **Keep as external proof** | Already exists; link out, do not rebuild |
| Pricing / About / Contact | **No** | Agency site pattern; not this product |
| Auth / settings / billing | **No** | PRD non-goals |
| Separate Health page | **No** | Inline pill is enough |
| Full analytics dashboard | **No** | PRD: avoid dashboard scope creep |
| Unsplash gallery / asset library | **No** | Not a CMS |

**Handoff note:** `FRONTEND_HANDOFF.md` said the first screen should not be *only* marketing. We still honor that by making the landing short, proof-led, and one click from the live product — not a multi-section sales site.

---

## 1. Page-planning product audit

### Phase 1 — What exists today

| Surface | Status | Location | Notes |
|---|---|---|---|
| `GET /health` | Complete | backend | Secret-safe readiness |
| `GET /assets/{key}` | Complete | backend | Miss generate / hit serve |
| `GET /api/runs` | Complete | backend | List runs |
| `GET /api/runs/{run_id}` | Complete | backend | Receipt JSON |
| `GET /api/verify/{run_id}` | Complete | backend | Integrity recompute |
| `GET /judge/{run_id}` | Complete | backend HTML | Proof page for humans |
| `frontend/` | **Missing** | — | Intentionally not built |
| Landing page | **Missing** | — | Required entry screen |
| Origin Studio | **Missing** | — | Required product screen |
| Nav / footer product pages | **N/A** | — | No SPA yet |

**Incomplete / stub pages:** none (no frontend at all).

**Missing pages (to build):** Landing, Origin Studio, in-app Receipt, History surface.

### Phase 2 — Implementation mapping

#### User journeys (MVP)

1. **Judge / demo (happy path)**  
   Open `/` landing → understand thesis in seconds → **Open origin studio** → see verified run without providers → choose mode → Generate → see `MISS-GENERATED` + image → Check B2 cache → see `HIT` → open receipt / verify.

2. **Skip-to-product**  
   Nav link “Studio” or direct `/studio` for return visits and demos.

3. **Failure path**  
   History or generate fail → open failed run → receipt + error type + safe message.

4. **Proof deep link**  
   `/runs/{id}` or link to `/judge/{id}` for external verification.

#### Component inventory (frontend)

| Component | Role | Data |
|---|---|---|
| `LandingPage` | Entry brand + thesis + CTA | health optional; real proof snapshot if available |
| `AppShell` | Top bar, layout (studio/receipt) | health |
| `HealthPill` | Online / unavailable | `/health` |
| `AssetStage` | Fixed-aspect media frame | blob URL / empty / error |
| `RequestComposer` | Mode + key + Generate + Check cache | client key gen + `/assets` |
| `EvidenceRail` | Headers + receipt fields | headers + `/api/runs/{id}` |
| `RunTimeline` | Honest stages only | derived from real responses |
| `HistoryPanel` | List recent runs | `/api/runs` |
| `ReceiptView` | Full run proof | receipt + `/api/verify` |
| `StatusChip` | MISS / HIT / failed / rate limit | real status only |
| `CopyButton` | Copy key / run id / hash | clipboard |

#### Data requirements

| Need | Source | Mock allowed? |
|---|---|---|
| Health | `/health` | No |
| Asset bytes | `/assets/{key}` | No |
| Cache headers | response headers | No |
| Receipt | `/api/runs/{id}` | No |
| Verify | `/api/verify/{id}` | No |
| History | `/api/runs?limit=20` | No |
| Seed showcase | verified run id above | Real receipt only |
| Mode labels | local constants Product / Lifestyle / Social | Yes (UI labels only) |
| Unique keys | client: `{prefix}/session-{id}.png` | Yes (key shape only) |

#### States to cover (all real)

Backend checking · Backend unavailable · Ready with verified run · Awaiting generate · Generating · MISS-GENERATED · HIT · Receipt loading · Verification passed · Verification failed · Rate limited · No matching rule · Provider failure + receipt link · Empty history · Image load failure.

### Phase 3 — Content wireframes

#### Page 0 — Landing `/` (entry)

Proof-led intro page. Short enough to leave in under 30 seconds. Good Fella editorial energy, not a SaaS feature farm.

| Section | Content | Rules |
|---|---|---|
| **Nav** | Qavelys wordmark · Studio · (optional) sample receipt link · health pill | Real health only |
| **Hero** | Headline: *Generate once. Serve from B2.* · One sentence: missing media becomes a validated B2 object with a receipt · Primary CTA: **Open origin studio** · Secondary: **See a verified run** | No stock hero photo; optional real B2 asset thumbnail from seed run |
| **How it works** | 4 steps as open rows (not cards): Request key → B2 miss → Generate + validate → Store + later HIT | Honest pipeline only |
| **Proof strip** | Real seed run facts: cache path MISS→HIT, provider/model, reject count, SHA snippet, link to receipt | No invented metrics |
| **Footer CTA** | Repeat **Open origin studio** · tagline | No pricing, no newsletter, no fake logos |

Landing states: backend checking (dim secondary proof optional), backend unavailable (CTA still routes to studio with clear banner), ready.

#### Page A — Origin Studio `/studio`

- **Top:** Qavelys · tagline · health pill · History · link back to Landing  
- **Stage:** Real image or honest empty (“No asset loaded yet”)  
- **Composer:** Product | Lifestyle | Social · generated unique key (read-only mono) · **Generate asset** · **Check B2 cache**  
- **Evidence:** Cache · Run ID · Provider · Model · Winner · Rejects · SHA-256 · Receipt link  
- **Timeline:** Requested → Generated or Loaded → Stored → Verified (labels only when true)  
- **History:** Recent runs; empty: “No runs yet. Generate an asset to create the first receipt.”  
- **No fake charts.**

#### Page B — Receipt `/runs/:runId`

- Status chip · final image if completed · B2 paths · winner/rejects · provider/model · verify checklist · open `/judge/{id}` · back to Studio  
- Failed: error type + receipt still shown · no fake image

#### Surface C — History (drawer or bottom strip)

- List from API · completed + failed · click loads Studio or Receipt  
- Loading skeleton without invented values · empty state with Generate CTA

#### Not wireframed (explicitly cut)

Pricing · testimonials · blog · partner logo walls · Unsplash mood boards · multi-page marketing site.

---

## 2. Product identity (locked)

| Field | Value |
|---|---|
| Name | Qavelys (KAV-eh-liss) |
| Tagline | Generate once. Serve from B2. |
| One-liner | When media is missing, generate once, validate, store the full run in B2, serve later from B2. |
| Entry screen | Landing `/` — short, proof-led story + CTA into product |
| Product screen | Origin Studio `/studio` — live miss / hit console |
| Stack | Vite + React + TypeScript + Tailwind in `frontend/` |
| Connection | Same-origin; dev proxy to `127.0.0.1:8000` |

**Mode → key prefix**

| Mode UI | Prefix | Rule id |
|---|---|---|
| Product | `product/` | product-hero |
| Lifestyle | `demo/` | demo-lifestyle |
| Social | `social/` | social-square |

Key shape: `{prefix}session-{timestamp-or-random}.png`  
Never showcase with stale `demo/lifestyle.png` as the main demo key.

---

## 3. Design system (Good Fella → Qavelys)

### Color

| Token | Hex | Use |
|---|---|---|
| `--bg` | `#EEEAE4` | Page (warm cream) |
| `--bg-muted` | `#F7F4EF` | Subtle zones |
| `--fg` | `#141314` | Text |
| `--fg-muted` | `#696869` | Secondary |
| `--brand` | `#FB460D` | Primary CTA, MISS accent, active mode |
| `--brand-soft` | `#FD8D68` | Hover |
| `--ok` | `#1F7A4C` | Verified / HIT success only |
| `--danger` | `#C0392B` | Fail / reject only |
| `--border` | `rgba(20,19,20,0.12)` | Hairlines |
| `--surface` | `#E4E0D9` | Stage chrome if needed |

Reference site also uses dark `#141314` / cream `#eee` and brand page mode `#fb460d`. Default Qavelys ship: **warm cream light**.

### Type

| Role | Spec |
|---|---|
| UI sans | Inter or DM Sans (free stand-in for Aktiv Grotesk) |
| Mono | Geist Mono / ui-monospace for keys, hashes, run ids |
| Headings | Compact, tight tracking (−0.025 to −0.05em) |
| Body | 16px / 1.5 |
| No hero-scale type inside evidence panels |

### Layout rules

- Open canvas; evidence as rows with hairline borders — **not** nested cards  
- Fixed aspect media stage (≈16:10) so state changes do not shift layout  
- B2 paths and hashes wrap; no horizontal overflow  
- Primary buttons solid (brand or near-black); **no ghost primary**  
- Icons + tooltips for icon-only actions  

### Honest language

Use: generative media origin · B2-backed asset request · media validation · deterministic candidate selection · verifiable run receipt · generated once, served from B2.

Do not claim: full S3 compatibility · signed S3 proxy · multi-provider fallback · AI visual-quality scoring · semantic prompt scoring · cryptographically signed receipts.

Validation is readability, format, dimensions, byte size, pixel limits; ties prefer smaller valid file.

### Playful microcopy (consumer-clear)

| Moment | Copy |
|---|---|
| Idle | Pick a vibe. We mint a fresh key. You press go. |
| Generating | Talking to the origin. This can take a few seconds. |
| Miss | First time for this key. Generated, validated, parked in B2. |
| Hit | Already in B2. Served without generating again. |
| Fail | Generation failed. We still wrote a receipt you can open. |
| Empty history | Your run list is quiet. First asset makes the first receipt. |

---

## 4. Animation system (extracted + adapted)

### Stack on Good Fella

GSAP 3.14 + ScrollTrigger + SplitText + ScrambleTextPlugin · Lenis · Motion · CSS transitions.

### Easings to ship as CSS tokens

```text
--ease-power2-out:     cubic-bezier(.33, 1, .68, 1)
--ease-power3-in-out:  cubic-bezier(.76, 0, .24, 1)
--ease-out-expo:       cubic-bezier(.16, 1, .3, 1)
--ease-out-back:       cubic-bezier(.34, 1.56, .64, 1)
--ease-link-wipe:      cubic-bezier(.625, .05, 0, 1)
```

### Good Fella patterns (reference)

| Pattern | Timing | Bring to Qavelys? |
|---|---|---|
| Preloader 12-col `scaleY` | 1500ms, +30ms stagger | **No** |
| Page transition columns | 1500ms | **No** |
| SplitText line rise | 0.8–1s expo.out, stagger 0.1 | Soft fade-up only |
| Brand/FG rect wipe on headlines | 0.45s power3.inOut | Optional short flash on MISS→HIT |
| Scramble text | 0.5s | Optional on mode labels hover only |
| Underline link wipe | 700ms dual scale-x | **Yes** on text links |
| AnimatedButton arrow swap | hover | **Yes** on primary CTA |
| Magnetic / scroll markers | quickTo | **No** |
| Hero ASCII depth parallax | 3.5s | **No** |
| Image scale 1.3 scroll parallax | scrub | **No** |
| Lenis smooth scroll | lerp 0.08–0.1 | Optional; not required |
| List fade-up | 0.6s y:12, stagger 0.08 | **Yes** history rows |
| Accordion height auto | expo.inOut ~0.8s | Drawer open if needed |

### Qavelys motion budget

| Interaction | Spec |
|---|---|
| Health online | Color + opacity 200ms |
| Mode change | 200–300ms active state; no stock crossfade |
| Generate active | Disable CTAs; gentle border pulse (loop) — **no fake %** |
| MISS / HIT chip enter | 300–400ms scale/fade `back.out` or power2 |
| Evidence fill | Stagger 40ms opacity only with real values |
| History row | opacity + y 8→0, 0.4s, stagger 0.06 |
| Copy toast | 150ms in / 200ms out |
| Drawer | 0.45s power3.inOut |
| `prefers-reduced-motion` | Instant state; no loops or scramble |

---

## 5. Screen specs (final)

### S0 — Landing `/` (must)

| Region | Content | Source |
|---|---|---|
| Nav | Brand, Studio, health | `/health` |
| Hero | Tagline, one sentence, primary CTA to `/studio` | Static honest copy |
| Pipeline | Four real steps | Product truth only |
| Proof strip | Seed run id, MISS→HIT story, optional real thumbnail | Receipt / verified run |
| Footer CTA | Open origin studio | Route to `/studio` |

**Landing do / don't**

- Do: brand, clarity, one path into the product, one real proof hook  
- Don't: long scroll sales page, fake stats, Unsplash lifestyle heroes, ghost CTAs, pricing  

### S1 — Origin Studio `/studio` (must)

| Region | Content | Source |
|---|---|---|
| Top bar | Brand, tagline, health, history, home | `/health` |
| Asset stage | Real PNG only | Verified run then `/assets` |
| Composer | Modes, unique key, Generate, Check cache | Client + API |
| Evidence rail | Cache, run id, provider, model, winner, rejects, sha, receipt | Headers + receipt |
| Timeline | Honest stages | Derived from real data |
| History | Recent runs | `/api/runs` |

### S2 — Receipt `/runs/:runId` (must)

Full receipt + live verify + link to `/judge/{run_id}` + back.

### S3 — History surface (should)

Drawer preferred (keeps stage visible). Bottom strip acceptable if faster.

### S4 — Health (must, not a route)

Top-bar pill on landing + studio. Expand only with fields `/health` already returns.

### Backend proof (keep)

`/judge/{run_id}` remains server-rendered. Frontend links out; does not reimplement.

---

## 6. API contract (frontend)

Proxy in dev:

```text
/health
/assets
/api
/judge
/openapi.json
→ http://127.0.0.1:8000
```

Browser uses **relative** paths only. No localhost hardcoded for production. No secrets in client env. No CORS-first architecture.

**Seed run for first paint**

| Field | Value |
|---|---|
| Run ID | `3a6e355e-84ee-4049-9a51-96962a5b11b7` |
| Asset key | `demo/curl-e2e-fixed-20260729112509.png` |
| Failed sample | `2f91024f-7c1b-4e92-b210-bab399e1d2da` |

---

## 7. Unsplash decision record

Earlier exploration listed Unsplash URLs for Product / Lifestyle / Social mood. After product audit against handoff + “no mock / no placeholders”:

**Decision: drop Unsplash from the build plan.**

Rationale:

1. Media stage is the product proof. Stock photos dilute “served from B2.”  
2. Mode meaning is carried by labels, key prefixes, and prompts in rules — not stock.  
3. Empty → real generate is a stronger demo than empty → stock → generate.  
4. Fewer network deps, fewer license/attribution footguns in a hackathon repo.

If a future polish pass needs mode icons, use simple inline SVG icons (package, sun, share), not Unsplash.

---

## 8. SR-71 build gates

| Gate | Deliverable | Review stop |
|---|---|---|
| 0 | Scaffold `frontend/`, tokens, fonts, proxy, health hook, router | Shell + health only |
| 1 | Landing `/` (hero, pipeline, proof strip, CTA) | Entry story + navigation |
| 2 | Studio shell `/studio` top bar + cream canvas | Chrome |
| 3 | Asset stage + verified run load | Real image or honest empty/error |
| 4 | Composer (modes, key, Generate, Check cache) | Live miss/hit |
| 5 | Evidence + timeline | Real headers/receipt/verify |
| 6 | History drawer/strip | Real list + failures |
| 7 | Receipt route | Deep link proof |
| 8 | Residual states + mobile (landing + studio) | No overflow / layout shift |
| 9 | Playwright: landing → studio miss/hit + CI + `memory.md` | Done criteria |

Never advance a gate with unresolved visual or data issues. Never edit approved sections without permission.

**Global rules every gate**

- No em dashes in UI copy  
- No nested cards, gradient orbs, fake charts, fake terminals  
- No ghost primary buttons  
- No mock runs / fake SHA / Lorem  
- No Unsplash (or any stock) as result media  
- Relative API paths only  
- Solid primary CTAs  

---

## 9. Acceptance criteria (frontend complete)

- Landing explains the product in one scroll without fake claims  
- Primary landing CTA reaches Origin Studio in one click  
- Nontechnical user understands the product without the README  
- Verified run renders in studio without calling external providers  
- Fresh explicit request can return `MISS-GENERATED`  
- Same key again returns `HIT`  
- Image, headers, receipt, verification are all real  
- Completed and failed runs appear in history  
- Every required loading / empty / success / error state exists  
- No secret in browser bundle  
- No production default to localhost  
- Desktop + mobile: no overlap / horizontal overflow  
- Playwright covers landing → studio primary flow at two widths  
- Frontend tests and build pass in CI  
- `memory.md` updated; commit authored only as MystiqueMide  

### Boundaries

- No deploy without MystiqueMide approval  
- No B2 lifecycle deletion rules  
- No bucket rename / historical receipt mutation  
- No AI co-author on commits  

---

## 10. File map (planned)

```text
frontend/
  package.json
  vite.config.ts          # proxy
  index.html
  src/
    main.tsx
    App.tsx
    styles/tokens.css
    api/client.ts
    hooks/useHealth.ts
    hooks/useRun.ts
    components/...
    pages/Landing.tsx
    pages/Studio.tsx
    pages/Receipt.tsx
```

Useful existing files: `docs/FRONTEND_HANDOFF.md`, `docs/DESIGN.md`, `docs/ARCHITECTURE.md`, `rules.json`, `backend/app/main.py`, `backend/app/judge.py`, `backend/tests/test_origin.py`, `memory.md`.

---

## 11. Open defaults (locked unless you override)

| Choice | Default |
|---|---|
| Theme | Warm cream light |
| History UI | Right drawer |
| Mode prefixes | product / demo / social as above |
| Entry route | Landing `/` |
| Product route | Studio `/studio` |
| Seed on studio load | Verified run `3a6e355e-…` |
| Unsplash | **Not used** |
| Extra marketing pages | **Not built** (landing only) |
| Animation intensity | Landing: soft hero enter + underline; studio: CTA hover + chip enter + list fade; no preloader/ASCII |

---

## 12. Approval checklist

Before Gate 0 execution, confirm:

- [ ] Screens: Landing → Studio + Receipt + History + Health pill  
- [ ] Unsplash: out  
- [ ] Design: Good Fella cream/orange, playful but proof-first  
- [ ] Motion: light adaptation, reduced-motion safe  
- [ ] No backend API rewrites unless blocked  

Reply **approve** (or list overrides) to start Gate 0.
