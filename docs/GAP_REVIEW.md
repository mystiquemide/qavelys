# Hackathon Gap Review

## Executive Verdict

BUILD BUT CUT SCOPE

The idea is strong, but the current PRD still leaves too much room for an engineering trap: "S3-compatible origin" can quietly become a protocol project instead of a winning Backblaze media demo. Build the first-request miss, Genblaze generation, B2 write, receipt, and second-request hit. Treat signed S3 proxy compatibility as bonus only.

Problem quality: 8/10. Real developer pain, clear production angle, but the phrase "missing media object" needs a visceral demo to land fast.

Sponsor integration: 9/10 if B2 controls miss/hit, metadata, manifests, rejected objects, lifecycle prefixes, and final serving. 6/10 if it becomes "generate media then upload to B2."

Originality: 8.5/10. Most teams will build generation apps. This is closer to infrastructure, which judges will remember if the demo is clean.

Judge experience risk: 7/10 today. The concept is smart, but abstract. The demo must show a broken site becoming fixed in seconds.

## What Already Works

- B2 is part of the product mechanism, not passive storage.
- Genblaze has a real job: generation, retries, fallback, manifests.
- The quality gate gives production readiness a visible proof point.
- The RunVault receipt layer makes the technical work reviewable.
- Cutting the dashboard is the right instinct.

## Highest Priority Problems

1. "S3-compatible" can kill the build.
   - Why it hurts: judges will not reward partial signature handling if the core media flow is unfinished.
   - Fix: define V1 as public origin endpoint plus B2 S3-compatible storage. Add full signed S3 proxy as stretch.
   - Impact: protects delivery.

2. The demo is too abstract unless framed around a broken site.
   - Why it hurts: "origin + manifest + receipt" sounds like backend plumbing.
   - Fix: open with a real page showing broken media placeholders, then reload as assets appear.
   - Impact: instant judge comprehension.

3. Quality gate could look fake.
   - Why it hurts: judges may think it is arbitrary scoring.
   - Fix: use simple deterministic checks plus one model check: dimensions, file size, prompt compliance, blur/NSFW if available, then store rejected candidates.
   - Impact: stronger proof.

4. B2 lifecycle rules are in the PRD but not locked.
   - Why it hurts: this is exactly where storage engineers notice depth.
   - Fix: implement prefixes: `final/`, `receipts/`, `manifests/`, `rejects/`, `sources/`, with lifecycle policy documented for `rejects/`.
   - Impact: sponsor-native credibility.

5. No final name.
   - Why it hurts: working-name projects feel less polished.
   - Fix: use a practical name now if clean naming drags. "OriginForge" is likely collision-prone, so keep "Generative S3 Origin" in docs until another naming round.
   - Impact: prevents naming from eating build time.

## Decisions That Must Be Locked Before More Code

- V1 endpoint shape: `/assets/{key}` or `/origin/{key}`, not full S3 protocol.
- Rule format: one `rules.json` with key pattern, prompt template, media type, providers, quality criteria.
- Object layout in B2.
- Receipt schema: prompt, model, provider, input hash, output hash, B2 keys, decision, timestamp, run id.
- Cache behavior: first miss generates, second request serves stored B2 object.
- Failure behavior: return pending/error receipt, never silently fail.
- Quality gate criteria.
- Demo asset type: pick images first. Video is stretch.
- Auth boundary: demo origin can be public, write credentials stay server-side.
- Verification invariant: receipt hash must match final object hash.

## Demo Plan

0:00-0:15, broken site
Show a landing/product/docs page with missing hero images. Emotion: "I know this problem."

0:15-0:35, one-line config
Show the asset URL now points to Generative S3 Origin. Emotion: "That is actually plug-and-play."

0:35-1:20, first request
Reload. Origin checks B2, sees miss, runs Genblaze, produces candidates. Emotion: "This is real infrastructure."

1:20-1:45, quality gate
Show one rejected candidate and one promoted final asset. Emotion: "This is production-minded."

1:45-2:10, B2 proof
Show final object, manifest, receipt, rejects prefix, and metadata in B2. Emotion: "Backblaze is central."

2:10-2:35, second request
Reload again. It serves from B2 immediately, no generation. Emotion: "This is a real origin."

2:35-3:00, verify endpoint
Paste asset URL, show lineage and hashes. Emotion: "Competitors cannot fake this easily."

## README Blueprint

1. Hook: "Missing media assets generate once, then serve from Backblaze B2 forever."
2. 60-second judge path with GIF or screenshots.
3. Architecture diagram: request -> B2 miss -> rules -> Genblaze -> quality gate -> B2 write -> receipt -> cache hit.
4. What uses Backblaze B2.
5. What uses Genblaze.
6. Object layout and receipt schema.
7. Quick start.
8. Demo script.
9. Proof section: screenshots, logs, B2 paths, hashes, tests.
10. Limitations: public origin V1, signed S3 compatibility planned.
11. Roadmap, short and honest.

Delete or avoid long market language. Move anything about startup TAM out of the README.

## Submission Checklist

### README

- Architecture diagram
- B2 bucket object tree screenshot
- Genblaze run log screenshot
- Receipt JSON example
- Quick start
- Test commands

### Demo Video

- Broken page
- First miss
- Genblaze run
- Quality rejection
- B2 object proof
- Second cache hit
- Verify page

### Submission Form

- Plain one-liner
- Public URL
- GitHub URL
- Provider/model list
- Exact B2 + Genblaze usage

### GitHub

- Clean repo
- `.env.example`
- `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/TASKS.md`
- Tests
- Sample `rules.json`
- No junk files

### Landing Page

- The actual demo first, not a marketing page.

### Social

- Short video clip: broken page to generated page.
- Tag Backblaze and mention B2 + Genblaze as the mechanism.

## Competitor Advantage Analysis

Typical teams will beat this on visual appeal because prompt-to-video demos are flashy. Beat them by making the infrastructure proof impossible to ignore: B2 bucket tree, second-request cache hit, receipt hash verification, and rejected candidate lifecycle. Their projects will look like toys. Yours should look like a primitive.

Typical teams may also ship faster because they avoid S3-like behavior. Beat that by cutting full S3 auth and building the origin flow only.

## Final Strategic Edge

Add a "Judge Proof" route: `/judge/{run_id}`.

It should show one page with the final asset, original missing key, B2 final path, B2 reject paths, manifest, receipt hash, provider/model list, first request timestamp, second request cache-hit timestamp, and a copyable curl command. Most teams will claim sponsor integration. This gives judges proof they can inspect in 20 seconds.
