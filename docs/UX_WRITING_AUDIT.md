# Qavelys UX Writing and Microcopy Audit

Date: 2026-07-29

Scope: landing, Studio, receipt, documentation, loading, empty, error, and
access-code states.

## Changes

| Location | Previous copy | Improved copy | Reason |
|---|---|---|---|
| Landing footer | Ready to run a key. | Ready to test the origin? | Names the user goal and avoids internal phrasing. |
| Landing footer | Pick Product, Lifestyle, or Social. Mint a unique key... | Choose a media type, create a unique key, generate once, and confirm that the next request is a B2 hit. | Replaces jargon and states the outcome. |
| Studio seed state | Mint a new key to generate, or check cache on this key. | Create a new key to generate, or check this key in B2. | Uses plain language and names the storage system. |
| Studio new-key state | Nothing loaded for this key yet. Press Generate asset. | Nothing is stored for it yet. Select Generate asset. | Describes storage state and uses device-neutral language. |
| Studio action | Mint new key | Create new key | Removes domain jargon from the primary workflow. |
| Access-code helper | None | Generation uses provider quota. The access code stays in this browser tab. | Explains why access is gated and how the code is handled. |
| Partial health | Backend up | Setup needed | Tells the user the system is not fully ready. |
| Retry hint | Tap to retry | Select to retry | Works for mouse, keyboard, touch, and assistive technology. |
| Receipt error | Raw request error only | Error plus “Return to the studio and choose another run.” | Gives a safe next step without exposing internals. |
| Unknown route | Landing page | This route doesn’t exist. | Makes the state explicit and provides recovery actions. |

## State Review

Loading states use visible text and status semantics. Errors do not blame the
user or reveal provider credentials. Empty history explains how to create the
first receipt. Paid generation uses an action-specific button and requires an
access code, while all proof browsing stays read-only.

No generic `Submit` actions remain. Primary commands use clear verbs:
`Open`, `Create`, `Generate`, `Check`, `Load`, `Refresh`, and `Retry`.

## Remaining Copy Risk

The term `origin` is technical but central to the product category and is
defined on the landing page and in documentation. `MISS-GENERATED` and `HIT`
are protocol evidence, so they remain literal rather than being softened.
