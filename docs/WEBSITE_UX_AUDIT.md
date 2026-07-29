# Website UX Audit · Qavelys

Live target: `http://localhost:5173/`
API: proxied `/health`, `/assets`, `/api`, `/judge`
Date: 2026-07-29 (second pass)
Method: website-ux-audit skill, judge simulation, live end-to-end run

**What changed since the first pass:** the Origin Studio shipped. The previous
audit's headline blocker ("primary CTA lands on a stub") is resolved. This pass
re-tests from scratch and finds a different set of blockers.

---

# Verification Pass · 2026-07-29 (third pass)

Re-tested every finding after the fix commit `c229455`.

## Verified fixed

| # | Finding | Evidence |
|---|---|---|
| C1 | Frontend uncommitted | `git ls-files frontend` → **44 files**. Working tree clean. |
| C2 | False `HIT`/`VERIFIED` on mint | Live: chips → `READY TO GENERATE`, image cleared, timeline reset to 4 unchecked, evidence rail → "Key minted. Not requested yet." No stale run ID or hash in DOM. |
| C2b | Caption mislabelled image | `loadedKey` state added; caption reads `Loaded: <key>` and warns when it differs from the pending key. |
| C5 | No README screenshots | 3 embedded, 8 committed under `docs/screenshots/`. All paths resolve. |
| C5b | `pytest` command failed | **43 passed** in 2.04s — matches the `SECURITY.md` claim exactly. |
| H4 | `'Not verified'` during load | `'Verifying…'` state added (`Studio.tsx:414`) plus a neutral `Verifying` chip. |
| H5 | No retry on failure | `canRetry` state + "Retry generate" control (`Studio.tsx:587`). |
| H8 | No OG tags | 7 present: `og:title/description/type/image`, `twitter:card/title/description`. |
| H9 | No repo link | GitHub link in the landing footer. |
| H10 | No `aria-live` | Added to the studio status message (`Studio.tsx:442`). |
| — | `BrandMark` double-announce | Brand link now reads "Qavelys", not "QavelysQavelys". |
| — | No frontend tests | **Playwright suite added: 12/12 pass** (6 desktop + 6 mobile), including a regression test named "mint new key clears stale HIT proof". |
| — | Build health | Clean. 274 KB JS / **84.74 KB gzip**. |

The regression test for C2 is the right call — that bug could silently return.

## Not yet verifiable

**H6 — `error_type` on failed history rows.** The code is correct on both sides
(`origin.py:297` appends it; `HistoryPanel.tsx:83` renders it), but the running
API does not return the field:

```
keys returned: run_id, asset_key, status, timestamp, provider, model,
               receipt_key, receipt_sha256      ← no error_type
```

Cause is a **stale process**, not a defect: uvicorn started `14:38:40`,
`origin.py` was modified `15:31:47`, and the server runs without `--reload`.
Restart the backend and re-check — failed rows should then read
`FAILED · provider_failure`. Until then the History panel still shows bare red
`FAILED` badges to a judge.

## Remaining gaps (new, minor)

1. **`og:image` is `/logo.svg`.** X, Facebook, LinkedIn, and Slack do not render
   SVG OG images, so the card will show no image despite the tags being present.
   Point it at a PNG — `docs/screenshots/landing-desktop.png` already exists.
   `og:url` is also absent.
2. **CI is still backend-only.** `.github/workflows/` contains only
   `backend-ci.yml`; no workflow runs the frontend build, `oxlint`, or the new
   Playwright suite. The tests exist but nothing enforces them.

## Revised assessment

Both submission blockers are cleared. **Functional MVP → 9**, **UX & Design
→ 8**, **Presentation → 8**; average moves **7.5 → ~8.0**.

**Verdict: Submit.** Restart the backend so `error_type` reaches the history
panel, and swap `og:image` to a PNG. Neither gates submission.

---

# Executive Summary

**Overall Assessment:** Strong

**Winning Probability:** 7/10

**Biggest Strength:** The core loop is real and I verified it live. I minted a
fresh key, generated, and confirmed HIT — producing a new run ID
(`45d4acdc-…`), a new SHA-256, a new `final/` key, and **9/9 integrity checks
passing**. This is not a mock. Very few hackathon entries survive that test.

**Biggest Weakness:** **The entire frontend is uncommitted.** `git ls-files
frontend` returns **0 files**. A judge who clones the repo gets a backend, a
README telling them to `cd frontend && npm install`, and no frontend to install.
Every UI strength in this audit is currently invisible to anyone but you.

---

# Critical Issues

### 1. The frontend does not exist in git

```
$ git ls-files frontend | wc -l
0
$ git status --short
?? frontend/
?? docs/screenshots/
```

Landing, Studio, Receipt — all untracked. The README documents a frontend quick
start that cannot work from a fresh clone. This is the single highest-severity
finding in the audit and it is a two-minute fix. Everything else is cosmetic by
comparison.

### 2. Minting a new key shows a false `HIT` + `VERIFIED`

Reproduced: load `/studio`, press **Mint new key**. The key changes to a
brand-new, never-generated path. The UI continues to show:

- `HIT` and `VERIFIED` status chips
- the **previous** seed image, captioned with the **new** key
- the previous run's Run ID, SHA-256, and final key in the Evidence rail
- a Timeline reading Requested / Loaded from B2 / Stored / Verified

So the studio asserts that a key which has never been generated is a verified B2
hit, and attaches another run's cryptographic proof to it. For a product whose
entire pitch is verifiable provenance, this is the most damaging possible bug —
a judge who mints a key and screenshots the result captures a false claim.

**Root cause** — `frontend/src/pages/Studio.tsx:183`:

```ts
const onMintKey = () => {
  if (busy) return
  setAssetKey(mintAssetKey(mode))
  setMessage('New unique key ready. Generate only after you press go.')
}
```

`headers`, `receipt`, `verify`, and the image are never cleared. `onModeChange`
(`Studio.tsx:175`) has the same defect.

**Fix:** clear derived proof state in both handlers.

```ts
const resetProof = () => {
  setHeaders(null); setReceipt(null); setVerify(null); replaceImage(null)
}
```

Related: the stage caption and `alt` both render `{assetKey}`
(`Studio.tsx:399,421`) — the *current* key, not the key the displayed image came
from. Track a separate `loadedKey` so the caption can never mislabel an image.

### 3. Provider reliability is a live-demo risk

`/api/runs?limit=20` returns **5 completed, 5 failed**. Failed receipts record
`genblaze.error_type: "provider_failure"` against the same
`black-forest-labs/flux.2-klein-4b` model that succeeds.

Mitigating context: the failures are historical dev-era runs (`task5-*`,
`curl-e2e-*`), some against models you no longer use (`flux.1-schnell`,
`gmicloud-image/seedream-5.0-lite`), and my live test succeeded on the first
attempt. But the backend has `max_retries=1` (`app/generation.py:143`) and no
cross-provider fallback, and a live generate takes **20–25 seconds** in a single
shot with no recovery path. If it fails on stage, there is no retry button.

### 4. The History panel shows judges a wall of `FAILED`

The studio's own history renders those 5 failures as red `FAILED` badges with no
reason attached, directly beneath your working demo. It is honest, and I would
not fake it — but a judge scrolling down reads "this thing fails half the time."
The receipt *does* store `error_type`; the UI just does not surface it.

### 5. README has zero screenshots, and its test command fails

`grep -cE "!\[|\.png\)" README.md` → `0`. There is no visual evidence in the
repo at all. Separately:

```
$ ./.venv/Scripts/python -m pytest -q
No module named pytest
```

The documented test command fails as written in the current environment (dev
requirements not installed). `docs/SECURITY.md` claims "43 backend tests pass" —
a judge who tries to confirm that gets an error.

---

# High Priority Fixes

1. `git add frontend docs && git commit` — restores the product to the repo.
2. Clear proof state on mint / mode change (Critical #2).
3. Track `loadedKey` separately from `assetKey` so captions never mislabel.
4. Replace `'Not verified'` with a pending state while `/api/verify` is inflight.
5. Add a **Retry** affordance on generation failure.
6. Surface `error_type` on failed history rows.
7. Add screenshots to the README (`docs/screenshots/` already exists, untracked).
8. Add OG/Twitter meta tags — currently zero.
9. Add a repo link to the site — currently zero external links anywhere.
10. Add `aria-live` to the studio status message (currently 0 live regions).

---

# Product Audit

| Route | Status | Judge value |
|---|---|---|
| `/` Landing | Complete | High — clear thesis, real proof strip |
| `/studio` | **Complete and working** | High — full miss→hit loop |
| `/runs/:runId` | Complete | Medium — works, slow, image-heavy |
| `/judge/:runId` | Backend HTML | High for verification |
| `/health`, `/assets`, `/api/*` | Complete | High |

### First impression (5 seconds)

- **What:** "Generate once. Serve from B2." — a generative media origin. Clear.
- **Why:** missing key → generated, validated, durable object. Clear.
- **Next:** "Open origin studio". Clear, and now it actually delivers.

The landing passes the 5-second test cleanly. No jargon wall, no purple-gradient
AI template, no fake dashboard screenshot.

### Judge in 60 seconds

- Understand the value: **yes**, from the hero alone.
- See real proof without spending quota: **yes** — the studio preloads the
  verified seed on mount.
- Run a fresh miss→hit themselves: **yes**, but it costs 20–25s plus a ~10s
  verify. Realistically 60–90 seconds for the complete loop.

That is the honest number. It fits a 3-minute demo, not a 60-second one.

### Honest claims

Copy matches reality. "No fake progress bars" is true — the button says
`Generating…` and blocks until the origin returns. The README's "Honest limits"
section correctly disclaims S3 completeness, signed proxy, multi-provider
fallback, and AI visual scoring. I found no overclaim in user-facing copy.

---

# Technical Audit

| Area | Finding |
|---|---|
| Stack | Vite 8, React 19, TS, Tailwind 4, React Router, FastAPI |
| Build | Clean — `tsc -b && vite build` in 345ms, 46 modules |
| Bundle | 272 KB JS / **84 KB gzip**, 26 KB CSS / 5.75 KB gzip. Healthy. |
| Console | Clean. Only the React DevTools notice. No errors, no warnings. |
| Same-origin | Vite proxy for `/health` `/assets` `/api` `/judge` |
| Generation | 20–25s end to end, `max_retries=1`, no cross-provider fallback |
| Verify | ~5–10s async; all 9 integrity checks pass on a live run |
| Receipt page | Works, ~9s to paint (blocks on full-size image fetch) |
| Rate limiting | Present — `GenerationRateLimitExceeded`, `Retry-After: 60` |
| Tests | 32 `def test_` across 7 backend files; **frontend: none** |
| CI | `backend-ci.yml` only — no frontend build, lint, or e2e in CI |
| Fonts | Google Fonts via CDN — external dependency at demo time |

### Async state handling

Two places assert a negative before the data arrives:

- Timeline renders `'Not verified'` when `verify === null` (`Studio.tsx:340`),
  which is the *loading* state, not a failure. For the first ~5–10s the flagship
  verified run displays "Not verified" beneath a section promising "Real
  receipt. Real hashes."
- The Evidence rail shows `Final key: n/a` during the same window.

Both are cosmetic in isolation and corrosive in aggregate, because the entire
product is a trust claim.

---

# UX Audit

### Landing — strong

| Criterion | Assessment |
|---|---|
| Hierarchy | Excellent. Display headline, one primary CTA, one secondary. |
| Consistency | Cream/orange tokens hold; mono reserved for data. Disciplined. |
| Layout | Asymmetric hero, generous air, editorial rather than dashboard. |
| Typography | DM Sans + Geist Mono. Confident scale. No serif/italic slop. |
| Modernity | Reads as a considered studio site, not an AI template. |
| Mobile | Verified at 390px and 320px — no horizontal overflow. |

### Studio — good, with the trust bug

Layout, mode pills, key composer, timeline, evidence rail, and integrity list
are all well-organised. The 7/5 split works. Verified no overflow at 390px.

Issues beyond Critical #2:

- Mid-generation the chips read `HIT · VERIFIED · GENERATING` simultaneously —
  three contradictory states at once, because the stale chips are never cleared.
- No `aria-live` region, so a 20–25 second wait is silent to screen readers.
- `BrandMark` sets `role="img"` + `aria-label="Qavelys"` + `<title>Qavelys</title>`
  inside a link that also renders the text "Qavelys" — announced as "Qavelys
  Qavelys, link". Mark it `aria-hidden` when adjacent text is present.

### Receipt — works, wrong emphasis

A page titled "Lineage and integrity" opens with a full-bleed image consuming
the entire viewport; the hashes require a long scroll. Invert it: proof above
the fold, image as supporting evidence.

### Cross-surface inconsistency

Landing and product use two different headers — landing has the hamburger MENU
and an orange CTA; studio has plain Home/Studio text links plus a `/studio ■
Online` chip. Defensible as marketing-vs-app, but the transition is abrupt.

### Navigation dead ends

Zero external links on the entire site. No GitHub, no docs, no API reference. A
judge who wants the code has nowhere to click. The landing footer is a single
line of text.

### Empty and error states

- Health-unavailable path exists and is handled.
- Generation failure sets an error message but offers **no retry control**.
- History has loading and error states.
- No 404 route observed for unknown paths.

---

# Security Audit

| Topic | Status |
|---|---|
| Client secrets | **Pass** — scanned `dist/` bundle for `nvapi-`, `gsk_`, B2 patterns. Clean. |
| `.env.local` | **Pass** — untracked, `.env.*` gitignored with `!.env.example`. |
| API surface | Relative paths, same-origin proxy. No CORS wildcard needed. |
| Rate limiting | Present, with `Retry-After`. |
| Key validation | Prefix, charset, segment, and size limits before any provider call. |
| Input caps | Prompts capped at 780 chars; 16M decoded-pixel cap on candidates. |
| Error handling | Provider failures return generic public messages. |
| XSS | Standard React escaping; keys and hashes render as text. |
| Third party | Google Fonts CDN — the only external request. |

**Accepted risks (documented, appropriate for a hackathon):** unauthenticated
generation on `/assets/{key}`, prompt visibility on receipts, and the pinned
`Pillow==11.3.0` constraint required by `genblaze-core==0.3.8`.

Nothing here blocks submission. The security posture is genuinely above average
for a hackathon entry.

---

# Competitive Analysis

| Landscape | Notes |
|---|---|
| Generic AI image apps | Crowded. Generate then upload; storage is passive. |
| CDN image optimizers | Transform and cache existing assets; never originate. |
| Media CMS / DAM | Human workflow; no origin-on-miss. |
| S3 event + Lambda generators | Closest infra analogue. Rarely demo-ready, and almost never ships a quality gate with stored rejects and verifiable receipts. |

**Strongest differentiator:** B2 as the *runtime decision surface*. The cache
result is the control flow, and every branch leaves a hash-verifiable artifact.
The `/api/verify` endpoint recomputing 9 checks against stored objects is the
part that is hard to fake and hard to copy in a weekend.

**Weakest differentiator:** the generation itself. It is one NVIDIA model behind
a thin abstraction. Any team can call the same endpoint.

**Easily copied:** the landing page, the mode pills, the key minting.
**Hard to copy in 48h:** the quality gate with reject retention, the B2 object
tree, and the integrity verifier.

---

# Rubric Scores

| Category | Score /10 | Why not higher |
|---|---:|---|
| Creativity & Innovation | 8 | Sharp reframing of storage as control flow. Not a novel model or technique. |
| Technical Execution | 8 | Real pipeline, clean build, no console errors. Loses points for the stale-state bug and zero frontend tests. |
| Functional MVP | 8 | Verified live end to end. Was 6 last pass. Held back by the false-HIT state and no retry path. |
| Problem Solving & Relevance | 8 | Real ops problem, well targeted. Narrow audience. |
| Impact & Market Potential | 7 | Credible niche for content-heavy apps; no auth, quotas, or multi-tenancy story. |
| Presentation & Storytelling | 7 | Landing tells it well, but no README screenshots, no OG tags, no demo video evidence in repo. |
| UX & Design Quality | 7 | Landing is 9-grade. Studio trust bug and async false-negatives pull the average down. |
| Scalability & Architecture | 7 | Clean origin design and honest limits. Single provider, single retry, no queue. |

**Average ≈ 7.5.** Presentation and UX are now the drag — Functional MVP was
the drag last pass and has been fixed.

### What moves the sub-8 categories to 9

- **Presentation → 9:** three screenshots in the README, OG tags, a repo link on
  the site, and a 90-second recorded demo.
- **UX → 9:** fix the stale proof state, add a pending verify state, add retry.
- **Impact → 9:** one paragraph on who pays and what the quota model is.
- **Scalability → 9:** name the second provider and show one fallback in a receipt.

---

# Top 5 Reasons This Could Fail

1. **A judge clones the repo and there is no frontend.** Everything else in this
   audit is moot if this is not fixed.
2. **A judge mints a key, sees `HIT · VERIFIED` on a key that was never
   generated, and concludes the receipts are theatre.** It is the one bug that
   attacks the core claim.
3. **A live generate hits `provider_failure` during judging** with no retry
   button and no fallback provider.
4. **The History panel's five red `FAILED` rows** frame the product as unreliable
   before the judge has formed their own view.
5. **No screenshots, no OG card, no repo link** — the submission under-sells work
   that is genuinely better than it looks.

---

# Top 5 Fixes For The Next 2 Hours

1. **Commit the frontend.** `git add frontend docs && git commit`. Two minutes,
   and it is the difference between a submission and a broken clone.
2. **Clear proof state on mint and mode change** (`Studio.tsx:175,183`), and add
   `loadedKey` so the stage caption cannot mislabel an image.
3. **Fix the async false-negatives:** `'Verifying…'` instead of `'Not verified'`
   while the verify call is inflight; hide `Final key: n/a` until resolved.
4. **Add a Retry button on generation failure**, and surface `error_type` on
   failed history rows so the red badges read as diagnostics, not defeat.
5. **README: three screenshots + fix the test command.** Install dev requirements
   or correct the documented invocation so the "43 tests pass" claim is checkable.

---

# Top 3 Fixes For The Final Hour

1. **Record the 90-second demo** — landing proof → mint → generate → HIT →
   integrity checks. This is your insurance against a live provider failure.
2. **Pre-warm a known-good key** immediately before judging, and keep the
   verified seed run ID pinned in the README for offline recovery.
3. **Add OG/Twitter meta tags and a GitHub link** in the footer. Fifteen minutes,
   and it changes how the submission link looks everywhere it is shared.

---

# Biggest Missed Opportunity

**The integrity verifier is your best asset and it is buried.**

Nine named checks — `receipt_hash`, `final_hash`, `final_receipt_link`,
`manifest`, `rejects`, `sources` — recomputed server-side against stored B2
objects, all passing on a run I created seconds earlier. That is the thing
competitors cannot fake, and it currently lives at the bottom of the studio's
right rail in 12px mono.

Put it on the landing page as a live, running check against the seed run. "Nine
integrity checks, recomputed from B2 right now" is a stronger headline than
anything currently in the hero, and it is already built.

---

# Final Verdict

## Fix Then Submit

The product crossed the line since the last audit. The loop is real — I minted a
key, generated an asset, confirmed a B2 HIT, and watched nine integrity checks
pass against a run that did not exist five minutes earlier. The backend is
disciplined, the security posture is above average, the landing is genuinely
well-designed, and mobile holds at 320px. On merit this is a 7.5–8.

But it is currently **unsubmittable as a repository**, because the frontend is
not in it. And the one UI bug I found attacks the exact claim the product is
built on: it will tell a judge that a never-generated key is a verified B2 hit.

Both are fixable inside an hour. Fix #1 and #2 from the two-hour list, then
submit — the rest is polish that raises the score rather than gating it.

Do not build new features. Commit what you have and make the studio stop lying
about state it has not loaded yet.

---

# Reality Check

1. **Would I recommend this to a friend today?** For the architecture idea, yes —
   origin-on-miss with verifiable receipts is a pattern worth stealing. As a
   dependency, not yet: single provider, one retry, no auth.

2. **Can a judge understand and use this in under 60 seconds?** Understand, yes.
   Use, no — a real generate is 20–25s plus verify, so the full loop is 60–90s.
   Understanding is instant; the demo needs three minutes.

3. **Does it feel polished compared to modern consumer apps?** The landing does.
   The studio is close, held back by contradictory status chips and premature
   negative states rather than by layout or craft.

4. **Does it feel like a winner?** It has the shape of one. The verifier is a
   genuinely differentiated asset. It does not yet *present* like a winner —
   no screenshots, no OG card, no repo link, and a history panel that leads with
   failures.

5. **Would it survive outside a hackathon?** The origin pattern would. The
   service would need auth, per-tenant quotas, a real queue, provider fallback,
   and a cost model before anyone could depend on it — all of which the README
   already declines to claim, which is the right call.

---

## Measured samples (this environment)

| Measurement | Result |
|---|---|
| Frontend production build | 345ms, 46 modules, clean |
| Bundle | 272 KB JS (84 KB gzip), 26 KB CSS (5.75 KB gzip) |
| Console errors | 0 |
| Live generate (fresh key) | ~20–25s, succeeded first attempt |
| Cache re-check | HIT confirmed |
| Integrity checks on live run | 9/9 pass |
| Receipt page paint | ~9s (blocks on full-size image) |
| Mobile overflow @ 390px / 320px | none |
| Run history | 5 completed / 5 failed |
| Frontend files in git | **0** |
| Backend tests defined | 32 across 7 files |
| Secrets in client bundle | none found |

**Live run created during this audit:**
`45d4acdc-5d75-49cd-aafa-713a8483231f` ·
`demo/session-20260729-141035-gnc3rv.png` ·
sha256 `f5b9d476…f66556e` · winner `candidate_1`, 1 reject · 9/9 integrity pass
