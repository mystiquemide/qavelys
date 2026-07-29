# Generative S3 Origin — Win Plan

## 1. Executive Verdict

BUILD BUT CUT SCOPE.

Build the origin miss/hit loop, not a full S3 proxy. The project can win if judges see Backblaze B2 acting as the runtime storage mechanism and Genblaze acting as the generation/retry/provenance engine. It will lose if the demo becomes a vague backend dashboard or if S3 signature compatibility eats the build.

The product should be judged as a production primitive:

> Missing media assets generate once, pass a quality gate, land in Backblaze B2 with receipts, then serve from B2 forever.

Do not lead with startup language. Lead with proof.

## 2. Estimated Judge Score

Current estimated score from PRD alone: 6.8/10.

Estimated score if the win plan is executed: 8.7/10.

Why the current score is not higher:

- No running proof yet.
- No locked endpoint contract.
- No final architecture.
- No B2 object tree proof.
- No Genblaze run proof.
- No demo screenshots.
- No tests.
- No final name.

The idea is stronger than most likely submissions. The material is still too early to survive an automated judge or a tired human judge without proof.

## 3. Scoring Surface Map

| Judging Surface | Score | Evidence Currently Present | Missing Evidence | Risk | Fix |
|---|---:|---|---|---|---|
| Real-world utility | 8 | PRD explains missing asset workflow and developer plug-in path | Running demo site with broken assets becoming fixed | MEDIUM | Build a real demo page and one-line config snippet |
| Production readiness | 6 | PRD defines quality gate, receipts, miss/hit cache behavior | Tests, error handling, idempotency, logs, retry/failure proof | HIGH | Add deterministic tests for miss, hit, duplicate request, bad rule, failed provider |
| Meaningful B2 orchestration | 7 | PRD includes object existence, writes, metadata, prefixes, manifests | Actual B2 bucket tree, lifecycle policy, object metadata screenshot | HIGH | Store `sources/`, `final/`, `rejects/`, `manifests/`, `receipts/` and document it |
| Meaningful Genblaze use | 7 | PRD requires Genblaze pipeline and provider fallback | Real Genblaze logs, provider/model list, manifest output | HIGH | Use Genblaze in the core path and screenshot the run receipt |
| Demo clarity | 6 | Demo idea exists in gap review | No storyboard assets, no video, no public URL | HIGH | Demo starts with broken site, then first request, B2 proof, second request, judge proof |
| Originality | 8 | Differentiated from generic generators | Naming and one-shot framing still generic | MEDIUM | Frame as a generative origin primitive, not a media app |
| Submission completeness | 4 | PRD and gap review saved | README, architecture, tasks, deployment, tests, screenshots missing | HIGH | Master Forge Phase 2 and build must produce exact required files |

## 4. Positioning Rewrite

Use this as the top README and submission framing:

> Generative S3 Origin turns missing media keys into durable Backblaze B2 assets. On the first request, the origin checks B2, reads a generation rule, runs Genblaze, quality-gates the candidates, stores the final asset plus rejected candidates and receipts in B2, then serves the result. On the second request, it is just a normal B2-backed asset hit.

What the project intentionally does not include:

- No full creative dashboard. The asset request is the interface.
- No full S3 proxy in V1. Signed S3 compatibility is stretch because the hackathon score comes from the media pipeline and B2 orchestration.
- No generic prompt-to-video flow. The product starts from a missing asset in an existing workflow.
- No database unless needed. B2 receipts are the hackathon proof record.

Short submission one-liner:

> A generative media origin: missing assets generate once with Genblaze, pass a quality gate, and serve from Backblaze B2 forever.

## 5. README Blueprint

1. Title and one-liner
   - Purpose: make the idea clear in 5 seconds.
   - Max length: 4 lines.
   - Required asset: one GIF or screenshot of broken page to generated page.

2. Judge path
   - Purpose: tell judges exactly what to inspect.
   - Max length: 6 bullets.
   - Required links: live demo, `/judge/{run_id}`, B2 proof screenshot, demo video.

3. Why this uses Backblaze B2 deeply
   - Purpose: prevent "just uploaded to storage" penalty.
   - Max length: one table.
   - Required proof: bucket prefix screenshot and object metadata screenshot.

4. Why this uses Genblaze deeply
   - Purpose: prove sponsor SDK usage.
   - Max length: one table.
   - Required proof: provider/model list, Genblaze run log, manifest.

5. Architecture
   - Purpose: make technical flow obvious.
   - Max length: one diagram plus 8 bullets.
   - Required diagram: request -> B2 miss -> rules -> Genblaze -> quality gate -> B2 writes -> receipt -> cache hit.

6. Demo script
   - Purpose: let a judge reproduce the win condition.
   - Max length: 10 steps.
   - Required proof: curl commands.

7. Object layout
   - Purpose: show production storage thinking.
   - Max length: one tree block plus one schema table.

8. Receipt schema
   - Purpose: show verification invariant.
   - Max length: one JSON example.

9. Quick start
   - Purpose: reproducibility.
   - Max length: one local path and one live path.
   - Required: `.env.example`, install, run, test.

10. Tests and proof
   - Purpose: automated judge and technical reviewer confidence.
   - Max length: one table.
   - Required: test command output, endpoint checks.

11. Limitations
   - Purpose: honest scope.
   - Max length: 5 bullets.
   - Must say: V1 is public origin, signed S3 proxy is stretch.

Must Include:

- Live URL.
- Demo video URL.
- `/judge/{run_id}` proof URL.
- Screenshots of B2 object tree and object metadata.
- Genblaze provider/model list.
- Receipt JSON.
- Test commands.
- Exact env vars.
- License.

Remove Immediately:

- Market size.
- Investor language.
- "world's first" unless proven.
- Long roadmap.
- Generic "AI-powered" filler.
- Future integrations that are not in the demo.
- Any claim that cannot be shown in logs, screenshots, tests, or code.

Repository hygiene:

- Use clean commits as MystiqueMide.
- Commit messages: `docs: add PRD`, `backend: add B2 origin lookup`, `backend: add Genblaze pipeline`, `test: cover origin miss and hit`, `docs: add judge proof`.
- Keep root clean: `backend/`, `frontend/` or `app/`, `docs/`, `examples/`, `tests/`.
- Include `.env.example`, never commit public docs with real secrets unless repo is private and user explicitly approves.
- Add a release tag only after MVP works: `v0.1-demo`.
- Include MIT license unless sponsor terms require otherwise.
- Add reproducibility script: `scripts/run-demo-check.sh`.

## 6. Architecture Locks

| Decision | Lock | Why Judges Care | Consequence If Changed Later |
|---|---|---|---|
| V1 endpoint | `/assets/{path}` public origin | Keeps demo simple and avoids S3 signature trap | Rewriting routing late breaks demo and docs |
| Storage model | B2 is system of record for final assets and receipts | Sponsor-native depth | Adding DB first weakens B2 story |
| Object prefixes | `sources/`, `final/`, `rejects/`, `manifests/`, `receipts/` | Shows production object organization | Changing prefixes breaks proof links |
| Rule model | `rules.json` maps key patterns to generation intent | Plug-and-play claim becomes real | Late rule changes break sample config |
| Quality gate | deterministic checks plus optional model check | Production readiness | Arbitrary scoring looks fake |
| Idempotency | same missing key cannot spawn duplicate active runs | Prevents race-condition questions | Duplicate generation wastes credits and looks unreliable |
| Receipt hash | final object hash must match receipt output hash | Verification proof | Without this, "proof" is just JSON |
| Failure state | failed run writes receipt with error state | No silent failures | Broken demos look like missing assets |
| Demo asset type | images first, video stretch | Keeps build feasible | Video-first risks slow unreliable demo |
| Auth boundary | server owns write credentials | Prevents credential leak | Client-side B2 keys are a disqualifying security smell |

## 7. Attack & Escape Review

| Attack | Expected Result | Mitigation | Automated Test | README Proof | Demo Proof |
|---|---|---|---|---|---|
| Duplicate first requests for same key | Two Genblaze jobs, conflicting writes | Per-key lock or pending receipt | Fire two concurrent requests and assert one run | Document idempotency behavior | Show second tab waits or returns pending |
| Fake receipt JSON | Judge cannot trust proof | Compute and display SHA-256 of final object and receipt | Modify asset and assert verify fails | Receipt schema includes hashes | `/judge/{run_id}` shows hash match |
| Rule path traversal | Attacker requests unsafe path | Normalize keys, deny `..`, deny absolute paths | Request `../secret` returns 400 | Security section | Optional curl proof |
| Unbounded generation abuse | Public endpoint burns credits | Demo allowlist or rate limit | Too many requests returns 429 | Limitations section | Not in main demo |
| Provider failure | Demo stalls | Timeout and fallback, then error receipt if all fail | Mock provider timeout | Failure handling table | Show one fallback or rejected candidate |
| Stale cached object after rule change | Old asset served when rule should regenerate | Rule hash included in receipt and cache key | Change rule hash, assert new run | Cache invariant | Optional judge proof |
| Metadata spoofing | Object metadata claims wrong provider | Receipt generated server-side only | Client cannot set provider metadata | Trust boundary section | B2 metadata screenshot |
| UI deception | Dashboard says stored but B2 lacks object | Verify endpoint checks B2 before PASS | Delete object, verify fails | Test table | Show curl verification |
| Missing env vars | App crashes | Startup config check with readable errors | Boot with missing vars | Setup docs | Not in demo |

## 8. Demo Storyboard

Maximum length: 3 minutes.

| Time | Screen | Narration | Action | Proof Created | Sponsor Tech | Judging Objective |
|---|---|---|---|---|---|---|
| 0:00-0:08 | Broken demo site | "This site has three media keys that do not exist yet." | Show broken hero/card images | Missing asset state | None yet | Problem clarity |
| 0:08-0:18 | Config snippet | "The only integration is changing the asset origin and adding rules." | Show `/assets/product/hero.png` and `rules.json` | Plug-in path | B2-compatible object path | Real utility |
| 0:18-0:45 | Network/log panel | "First request checks Backblaze B2. It misses." | Reload page | B2 HEAD miss log | Backblaze B2 | Sponsor depth |
| 0:45-1:15 | Pipeline log | "The rule triggers Genblaze to generate candidates with provider fallback." | Show run stages | Genblaze run id | Genblaze | Technical depth |
| 1:15-1:35 | Quality gate | "One candidate fails the gate. The best asset is promoted." | Show reject and promote | Rejected candidate receipt | Genblaze + B2 | Production readiness |
| 1:35-1:55 | B2 bucket | "B2 stores source, final, reject, manifest, and receipt objects." | Show bucket tree | Object tree screenshot | Backblaze B2 | Sponsor depth |
| 1:55-2:15 | Demo site reload | "Second request is a normal B2-backed hit." | Reload page | Cache hit timestamp | Backblaze B2 | Real product behavior |
| 2:15-2:45 | `/judge/{run_id}` | "The judge can verify every claim from one page." | Open proof page | Hashes, provider list, B2 paths | B2 + Genblaze | Evidence |
| 2:45-3:00 | README proof links | "The repo includes tests and reproduction commands." | Show test table | Test command output | Both | Submission confidence |

Judge Double-Click Review:

- Broken site frame can look staged. Fix: show exact requested asset URL and B2 miss log.
- Pipeline frame can look like fake logs. Fix: include run id, timestamps, provider names, and source code link.
- Quality gate can look arbitrary. Fix: show concrete checks and failed reason.
- B2 proof can look like manual upload. Fix: show receipt references the same request key and timestamp.
- Second request can look like browser cache. Fix: log B2 hit server-side and disable browser cache in response.
- Judge proof can look like a static page. Fix: include copyable curl that re-fetches the receipt and verifies hash.

## 9. Frontend Identity

Avoid looking like another dashboard or AI landing page.

Visual metaphor: origin console, not SaaS dashboard. The interface should feel like a live object pipeline with a left-to-right request path.

Interaction style:

- First screen is the actual demo page with missing assets.
- A narrow proof rail shows request state: `MISS -> GENERATE -> GATE -> STORE -> HIT`.
- Click any asset to open its receipt.
- `/judge/{run_id}` is dense, readable, and evidence-first.

Typography:

- Use a restrained technical font pairing.
- Small headings, high legibility.
- No oversized marketing hero.

Color logic:

- Neutral base, Backblaze orange as action/proof accent, green only for verified states, red only for rejects/failures.
- Avoid dark-blue dashboard sameness.

Motion:

- Minimal state transitions when an object moves through miss/generate/gate/store/hit.
- No decorative animation.

Empty states:

- Missing asset state must be visible and intentional: "B2 MISS, waiting for generation rule."

Success moment:

- Final asset appears in the page and the proof rail switches to "B2 HIT" on reload.

Memorable screenshot:

- Left: once-broken page now populated.
- Right: proof rail showing `B2 HIT`, final hash, manifest, reject count.

## 10. Social Strategy

Do not post generic build-in-public updates. Every post needs a proof artifact.

| Date | Hook | Proof | Asset | Lesson | CTA |
|---|---|---|---|---|---|
| Jul 29 | "Most AI media demos upload files to storage. I am making storage decide when media should exist." | PRD/gap review screenshot | Architecture sketch | B2 can be runtime infrastructure | Ask Backblaze builders what B2 proof they want to see |
| Jul 30 | "First request: B2 miss. Second request: B2 hit. That is the whole product." | Curl log | Terminal clip | Simple beats dashboard scope | Ask for edge cases |
| Jul 31 | "The rejected AI outputs are as important as the final asset." | Reject prefix screenshot | B2 bucket tree | Production systems keep failure evidence | Ask if lifecycle policy should delete rejects |
| Aug 1 | "A judge should be able to verify the whole run in 20 seconds." | `/judge/{run_id}` screenshot | Short screen recording | Proof pages beat claims | Invite testers |
| Aug 2 | "Broken site to generated site in under a minute." | Demo video draft | Video clip | Demo clarity matters | Ask for last-minute review |
| Aug 3 | "Submitted: missing media assets generate once, then serve from B2 forever." | Final demo and repo | Final video | Sponsor-native primitives stand out | Link submission |

## 11. Day-by-Day Execution Plan

| Day | Objective | Deliverable | Exit Criterion | Risk | Backup Plan |
|---|---|---|---|---|---|
| Jul 29 | Lock docs and API contract | PRD, gap review, win plan, architecture tasks | User approves Phase 1 and Phase 2 docs | Naming delay | Use working name |
| Jul 30 | Backend origin path | FastAPI endpoint, B2 existence check, B2 write/read, local tests | `curl /assets/demo/hero.png` returns MISS then stored result in fixture mode | B2 keys missing | Use local MinIO only until B2 keys arrive, keep B2 adapter ready |
| Jul 31 | Genblaze + quality gate | Genblaze pipeline adapter, rule parser, candidate scoring, reject/final writes | One real Genblaze run writes final, reject, manifest, receipt | Provider keys fail | Use simplest available provider, image-only |
| Aug 1 | Judge proof and demo site | `/judge/{run_id}`, demo page, proof rail | Demo page shows miss/generate/store/hit and judge page verifies hash | UI scope creep | Static page with logs |
| Aug 2 | README, tests, video draft | README, architecture diagram, screenshots, endpoint tests, first demo video | Full local and deployed preview pass, no broken links | Deployment issue | Record localhost/VPS demo |
| Aug 3 | Submission polish | Final video, final README, submission text, screenshots | All links work, video plays, repo clean, submitted before 5 PM EDT | Last-hour failure | Submit stable build, not latest experiment |

Critical path items that cannot slip:

- B2 miss/hit path.
- Genblaze real run or clearly documented provider mode.
- Receipt hash verification.
- `/judge/{run_id}`.
- Demo video.

## 12. Submission Preflight Checklist

Repository:

- [ ] Git author configured as MystiqueMide.
- [ ] Clean README at root.
- [ ] `docs/PRD.md` present.
- [ ] `docs/ARCHITECTURE.md` present.
- [ ] `docs/TASKS.md` present.
- [ ] `docs/GAP_REVIEW.md` present.
- [ ] `docs/WIN_PLAN.md` present.
- [ ] `.env.example` present with no secrets.
- [ ] License present.
- [ ] Tests present.
- [ ] No junk files, generated caches, or accidental secrets.

README:

- [ ] One-line pitch at top.
- [ ] Live URL.
- [ ] Demo video URL.
- [ ] Architecture diagram.
- [ ] B2 usage table.
- [ ] Genblaze usage table.
- [ ] Object tree screenshot.
- [ ] Receipt JSON example.
- [ ] Quick start.
- [ ] Test commands.
- [ ] Limitations are honest and short.

Demo:

- [ ] Broken page is visible.
- [ ] B2 miss is visible.
- [ ] Genblaze run is visible.
- [ ] Quality reject is visible.
- [ ] B2 object tree is visible.
- [ ] Second request B2 hit is visible.
- [ ] `/judge/{run_id}` is visible.
- [ ] Demo finishes under 3 minutes.

Video:

- [ ] Audio clear.
- [ ] Text readable at 1080p.
- [ ] No dead time.
- [ ] Thumbnail shows broken-to-generated transition or proof rail.
- [ ] Video link public.

Submission form:

- [ ] Project name.
- [ ] Plain one-liner.
- [ ] Public URL.
- [ ] GitHub URL.
- [ ] Demo video URL.
- [ ] Provider/model list.
- [ ] Backblaze B2 usage.
- [ ] Genblaze usage.
- [ ] Required disclosures.
- [ ] Team information.

Proof links:

- [ ] `/judge/{run_id}` public.
- [ ] B2 object screenshot.
- [ ] Genblaze run screenshot.
- [ ] Test output screenshot or CI link.
- [ ] Deployment URL.

Environment:

- [ ] B2 endpoint configured.
- [ ] B2 bucket configured.
- [ ] B2 key id configured.
- [ ] B2 application key configured.
- [ ] Genblaze/provider keys configured.
- [ ] Production env vars verified.

## 13. Immediate Kill List (things to remove)

- Full signed S3 proxy as V1 requirement.
- Run history dashboard as core scope.
- Video generation as a must-have.
- Multi-tenant accounts.
- Auth UI.
- Database-first architecture.
- Broad prompt studio.
- Startup TAM language.
- Any "world's first" claim.
- Any feature not visible in the 3-minute demo.

## 14. Immediate Build List (highest ROI additions)

1. `/assets/{key}` origin endpoint.
2. B2 `HEAD` miss and hit logging.
3. `rules.json` parser with one image rule.
4. Genblaze image generation pipeline.
5. Quality gate with reject/final promotion.
6. B2 object prefixes: `sources/`, `final/`, `rejects/`, `manifests/`, `receipts/`.
7. Receipt JSON with hashes and provider metadata.
8. `/judge/{run_id}` proof page.
9. Demo page with broken assets.
10. Tests for miss, hit, duplicate request, bad rule, hash mismatch.

## 15. The Card No One Else Holds

The strongest proof is a public `/judge/{run_id}` page tied to a live B2 object.

It must show:

- Original missing asset key.
- First request timestamp.
- Second request cache-hit timestamp.
- B2 source, final, reject, manifest, and receipt paths.
- Provider and model list from Genblaze.
- Quality gate decision and reject reason.
- Final asset SHA-256.
- Receipt SHA-256.
- Copyable curl command that independently verifies the receipt and asset hash.

Competitors can fake a polished media generator. They will struggle to fake an independently checkable storage and provenance trail before the deadline.
