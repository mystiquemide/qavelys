# Hallmark audit · Qavelys landing

/* Hallmark · audit · target: frontend landing `/` · 2026-07-29  
 * genre (inferred): modern-minimal / editorial hybrid  
 * pre-emit critique: P4 H4 E4 S4 R4 V3  
 */

**Scope:** live `http://127.0.0.1:5173/` + `frontend/src/pages/Landing.tsx` and landing components.  
**Mode:** audit only. No redesign. No edits.

---

## Pre-flight (project)

| Signal | Finding |
|---|---|
| Fonts | DM Sans + Geist Mono (index.html Google Fonts) |
| Palette | Tailwind v4 `@theme` cream `#EEEAE4`, brand `#FB460D`, ink `#141314` (`index.css`) |
| Motion | CSS only (underline wipe, menu, landing-enter). No framer/gsap |
| Framework | Vite + React + TS |
| design.md | None (not system-managed) |
| Hallmark stamp | None on landing CSS |

---

## Structural fingerprint

| Axis | Observed |
|---|---|
| Macrostructure | Proof-led product entry: nav overlay → asymmetric hero (copy + media) → numbered pipeline rows → evidence dl → footer CTA |
| Not AI template | Avoids centered hero + 3 equal feature cards + generic logo cloud |
| Nav | Good Fella-style fixed 3-col (Logo · Menu · CTA) + flyout (N-adjacent to mega/minimal hybrid) |
| Footer | Statement + dual CTA (Ft-adjacent statement, not 4-col link farm) |
| Proof honesty | Real seed run metrics; real B2 image when API up |

**Variety score note:** Landing is intentionally one product system (Good Fella reference + Qavelys tokens). Not multi-page diversification yet.

---

## Findings

### Critical (0)

None that ship as pure slop.

### Major (4)

1. **README vs product drift**  
   - **Tell:** Documentation lag / false readiness signal  
   - **Where:** `README.md` L11–12 (“Frontend work is intentionally paused”)  
   - **Severity:** major  
   - **Fix:** Update README to document landing + studio routes, `frontend/` start, and current demo path.

2. **Studio / Receipt still shell pages**  
   - **Tell:** Incomplete product surface after strong marketing entry  
   - **Where:** `frontend/src/pages/Studio.tsx`, `Receipt.tsx`  
   - **Severity:** major (product, not pure visual slop)  
   - **Fix:** Ship working studio console so the primary CTA lands on the real product, not a stub.

3. **Leftover Vite boilerplate assets**  
   - **Tell:** Dead weight / accidental AI-scaffold residue  
   - **Where:** `frontend/src/App.css`, `frontend/src/assets/react.svg`, `vite.svg`, `hero.png` (if unused)  
   - **Severity:** major for repo hygiene  
   - **Fix:** Delete unused boilerplate; keep only brand assets under `public/`.

4. **Hero empty-state still slightly instructional**  
   - **Tell:** Dev-console tone in consumer-facing product  
   - **Where:** `LandingHero.tsx` empty media copy  
   - **Severity:** major if judges hit offline API; minor when API up  
   - **Fix:** Product phrasing only: “Origin service offline” + retry, no port/ops flavor in primary UI.

### Minor (6)

1. **No Hallmark / design stamp**  
   - **Where:** `index.css`  
   - **Fix:** Optional stamp comment recording macrostructure + theme for future runs.

2. **Section eyebrows on every block**  
   - **Tell:** Over-regular editorial kicker rhythm (How it works / Verified run)  
   - **Where:** `LandingHowItWorks.tsx`, `LandingProofStrip.tsx`  
   - **Fix:** Drop one eyebrow or vary hierarchy so not every section opens the same way.

3. **Menu flyout dim layer uses opacity overlay**  
   - **Where:** `LandingHeader.tsx`  
   - **Fix:** Acceptable; ensure `prefers-reduced-motion` doesn’t depend on long transitions only (already has CSS reduce).

4. **Primary button arrow character `→`**  
   - **Where:** `PrimaryButton.tsx`  
   - **Fix:** Fine; ensure accessible name is the text not the glyph alone (already is).

5. **Seed asset load ~3s first hit**  
   - **Where:** proof media via `/assets/...`  
   - **Fix:** Preload or show progressive figure with dimensions reserved (aspect already locked).

6. **Backend path `/judge/` still in hrefs**  
   - **Where:** LandingHeader, LandingProofStrip, LandingFooterCta  
   - **Fix:** Keep path; never surface the word “judge” in UI (already renamed). Long-term alias route `/reports/{id}`.

---

## Slop-test spot check (landing)

| Gate theme | Result |
|---|---|
| Invented metrics | Pass (seed handoff facts) |
| 3-card feature grid | Pass (open rows) |
| Gradient orbs / glass | Pass |
| Centered marketing stack only | Pass (asymmetric hero) |
| Fake browser chrome | Pass |
| Em dashes in UI | Pass |
| Italic display headers | Pass |
| Stock Unsplash as product | Pass |
| Ghost primary CTAs | Pass |

---

## Score (1–5)

| Axis | Score | Note |
|---|---:|---|
| Philosophy | 4 | Origin thesis is clear and honest |
| Hierarchy | 4 | Strong H1; evidence denser below |
| Execution | 4 | Tokens consistent; build green |
| Specificity | 4 | Real B2 proof, not generic SaaS |
| Restraint | 4 | Open canvas, few effects |
| Variety | 3 | Single page system; not yet multi-surface |

**Count: 0 critical · 4 major · 6 minor**

---

## Verdict (Hallmark)

Landing **does not read as default AI SaaS slop**. Strong reference-led structure, real proof, restrained motion. Biggest Hallmark risk is **product depth mismatch**: a polished entry into a stub studio. Fix studio before more landing polish.
