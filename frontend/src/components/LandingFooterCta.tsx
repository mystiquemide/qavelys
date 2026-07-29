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
    <footer className="border-t border-border" aria-label="Site footer">
      <section
        className="mx-auto w-full max-w-[1600px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24"
        aria-labelledby="footer-cta"
      >
        <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between lg:gap-12">
          <div className="max-w-xl">
            <h2
              id="footer-cta"
              className="text-3xl font-medium tracking-tight text-fg sm:text-4xl"
            >
              Ready to test the origin?
            </h2>
            <p className="mt-3 text-base leading-relaxed text-fg-muted">
              Choose a media type, create a unique key, generate once, and
              confirm that the next request is a B2 hit.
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

        <div className="mt-12 flex flex-col gap-3 border-t border-border pt-6 text-xs text-fg-muted sm:flex-row sm:items-center sm:justify-between">
          <p>© 2026 Qavelys. Generate once. Serve from B2.</p>
          <nav className="flex flex-wrap items-center gap-x-5" aria-label="Footer">
            <TextLink to="/docs">Documentation</TextLink>
            <TextLink to="/docs/security">Security</TextLink>
            <TextLink href="/api/docs">API explorer</TextLink>
            <a
              href="https://github.com/mystiquemide/qavelys"
              className="inline-flex min-h-11 items-center font-medium text-fg transition-colors hover:text-brand"
              target="_blank"
              rel="noreferrer"
            >
              GitHub
            </a>
          </nav>
        </div>
      </section>
    </footer>
  )
}
