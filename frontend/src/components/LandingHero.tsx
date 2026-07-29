import { PrimaryButton } from './PrimaryButton'
import { TextLink } from './TextLink'
import { VERIFIED_PROOF } from '../config/proof'
import { useProofAsset } from '../hooks/useProofAsset'
import type { HealthState } from '../api/types'

type Props = {
  health: HealthState
}

/**
 * L2 Hero — SR-71 section only.
 *
 * Exact copy:
 * - Label: Generative media origin
 * - H1: Generate once. Serve from B2.
 * - Body: When an app requests a missing media key, Qavelys generates
 *   candidates, validates them, stores the full run in Backblaze B2,
 *   and serves every later request as a normal durable object.
 * - Primary CTA: Open origin studio → /studio
 * - Secondary: See a verified run → /runs/{seed}
 *
 * Layout (Good Fella open canvas):
 * - 12-col: copy span 7, media span 5
 * - Left-aligned type, large tracking-tight headline
 * - Media sits on canvas with hairline top/bottom only (no card shell)
 * - Real B2 seed asset only; never Unsplash
 *
 * Do not touch: L1 LandingHeader, L3+ sections (not present yet).
 */
export function LandingHero({ health }: Props) {
  const backendOnline = health.status === 'online'
  const proofAsset = useProofAsset(backendOnline)

  return (
    <section
      className="grid grid-cols-1 items-end gap-12 pb-20 pt-10 lg:grid-cols-12 lg:gap-12 lg:pb-28 lg:pt-16"
      aria-labelledby="landing-hero"
    >
      <div className="flex flex-col gap-7 lg:col-span-7 lg:pb-2">
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-brand">
          Generative media origin
        </p>

        <h1
          id="landing-hero"
          data-testid="landing-headline"
          className="max-w-[13ch] text-[clamp(2.75rem,7vw,5rem)] font-medium leading-[1.02] tracking-[-0.035em] text-fg"
        >
          Generate once. Serve from B2.
        </h1>

        <p className="max-w-xl text-base leading-relaxed text-fg-muted sm:text-lg">
          When an app requests a missing media key, Qavelys generates
          candidates, validates them, stores the full run in Backblaze B2, and
          serves every later request as a normal durable object.
        </p>

        <div className="flex flex-wrap items-center gap-x-6 gap-y-4 pt-1">
          <PrimaryButton to="/studio" data-testid="hero-open-studio">
            Open origin studio
          </PrimaryButton>
          <TextLink to={`/runs/${VERIFIED_PROOF.runId}`}>
            See a verified run
          </TextLink>
        </div>

        {health.status === 'unavailable' && (
          <p className="text-sm text-danger" role="status">
            API unavailable. Studio still opens; live generation needs the
            origin service.
          </p>
        )}
      </div>

      <div className="lg:col-span-5">
        {/* Open canvas media: hairlines only, no card chrome */}
        <figure className="w-full">
          <div className="relative aspect-[16/10] w-full overflow-hidden border-y border-border bg-surface">
            {proofAsset.status === 'ready' ? (
              <img
                src={proofAsset.objectUrl}
                alt={`Verified asset ${VERIFIED_PROOF.assetKey}`}
                className="size-full object-cover"
              />
            ) : (
              <div className="flex size-full flex-col justify-end gap-2 p-5 sm:p-6">
                <p className="font-mono text-[11px] break-all text-fg-muted">
                  {VERIFIED_PROOF.assetKey}
                </p>
                <p className="max-w-sm text-sm text-fg-muted">
                  {proofAsset.status === 'loading' ||
                  health.status === 'checking'
                    ? 'Loading proof image from B2…'
                    : health.status === 'unavailable'
                      ? 'Start the origin service to load the real B2 asset.'
                      : proofAsset.status === 'missing'
                        ? 'Proof image unavailable. Verified facts below still hold.'
                        : 'Waiting for the origin service…'}
                </p>
              </div>
            )}
          </div>

          <figcaption className="mt-3 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 font-mono text-[11px] text-fg-muted">
            <span className="min-w-0 break-all">
              {proofAsset.status === 'ready' && proofAsset.cache
                ? proofAsset.cache
                : proofAsset.status === 'missing'
                  ? 'UNAVAILABLE'
                  : 'CHECKING'}
              {' · '}
              {VERIFIED_PROOF.width}×{VERIFIED_PROOF.height}
            </span>
            <span className="shrink-0 text-brand">{VERIFIED_PROOF.winner}</span>
          </figcaption>
        </figure>
      </div>
    </section>
  )
}
