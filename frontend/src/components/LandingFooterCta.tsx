import { PrimaryButton } from './PrimaryButton'
import { TextLink } from './TextLink'
import { VERIFIED_PROOF } from '../config/proof'

/**
 * L5 Footer CTA — SR-71 section only.
 *
 * Exact intent:
 * - Headline + one line of product copy
 * - Primary: Open origin studio
 * - Secondary: Open run report (existing backend report page)
 * - Tagline close
 * - No pricing, newsletter, or fake logos
 *
 * Do not touch L1–L4.
 */
export function LandingFooterCta() {
  return (
    <section
      className="border-t border-border py-16 pb-24 lg:py-24 lg:pb-32"
      aria-labelledby="footer-cta"
    >
      <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between lg:gap-12">
        <div className="max-w-xl">
          <h2
            id="footer-cta"
            className="text-3xl font-medium tracking-tight text-fg sm:text-4xl"
          >
            Ready to run a key.
          </h2>
          <p className="mt-3 text-base leading-relaxed text-fg-muted">
            Pick Product, Lifestyle, or Social. Mint a unique key. Generate
            once. Check B2 cache. Keep the receipt.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-x-6 gap-y-4">
          <PrimaryButton to="/studio" data-testid="cta-open-studio">
            Open origin studio
          </PrimaryButton>
          <TextLink href={`/judge/${VERIFIED_PROOF.runId}`}>
            Open run report
          </TextLink>
        </div>
      </div>

      <p className="mt-12 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-fg-muted">
        <span>Qavelys · Generate once. Serve from B2.</span>
        <a
          href="https://github.com/mystiquemide/qavelys"
          className="font-medium text-fg transition-colors hover:text-brand"
          target="_blank"
          rel="noreferrer"
        >
          GitHub
        </a>
      </p>
    </section>
  )
}
