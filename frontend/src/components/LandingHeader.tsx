import { useEffect, useState } from 'react'
import type { HealthState } from '../api/types'
import { VERIFIED_PROOF } from '../config/proof'
import { Link } from '../lib/router'
import { useNavigate } from '../lib/router-state'
import { BrandMark } from './BrandMark'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
}

/**
 * L1 Nav — Good Fella structure adapted for Qavelys.
 *
 * Reference (good-fella.com HeaderClient):
 * - fixed inset-x-0 top-0, transparent over the page
 * - desktop: 3-col grid → Logo | Menu | brand CTA
 * - mobile: 2-col → Logo | Menu (CTA hidden)
 * - links live in the flyout, not inline in the bar
 * - scrollY > 50 → surface bar + slight horizontal inset
 * - Menu / Close label: uppercase tracking-tight + 2-line icon
 *
 * Qavelys mapping:
 * - Logo → Qavelys wordmark
 * - Menu flyout → Studio, Verified run, Run report
 * - headerCta → Open studio (routes to /studio)
 * - Health status lives in the flyout (not a pill in the bar)
 */
export function LandingHeader({ health, onRetryHealth }: Props) {
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 50)
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  useEffect(() => {
    if (!menuOpen) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menuOpen])

  useEffect(() => {
    document.body.style.overflow = menuOpen ? 'hidden' : ''
    return () => {
      document.body.style.overflow = ''
    }
  }, [menuOpen])

  const close = () => setMenuOpen(false)

  const go = (path: string) => {
    close()
    navigate(path)
  }

  const healthLabel =
    health.status === 'checking'
      ? 'Checking backend'
      : health.status === 'unavailable'
        ? 'Backend unavailable'
        : health.data.b2.configured && health.data.genblaze.configured
          ? 'Origin online'
          : 'Backend online'

  const healthColor =
    health.status === 'unavailable'
      ? 'bg-danger'
      : health.status === 'online' &&
          health.data.b2.configured &&
          health.data.genblaze.configured &&
          (!health.data.origin.generation_auth_required ||
            health.data.origin.generation_auth_configured)
        ? 'bg-ok'
        : 'bg-fg-muted/50'

  // Good Fella: top=0, scrolled=16px inset on the bar container
  const barInset = scrolled || menuOpen ? (menuOpen ? 16 : 16) : 0

  return (
    <>
      {/* Dim layer when menu open — Good Fella uses fixed overlay */}
      <div
        className={[
          'fixed inset-0 z-[40] bg-fg/30 transition-opacity duration-500 ease-out',
          menuOpen
            ? 'pointer-events-auto opacity-100'
            : 'pointer-events-none opacity-0',
        ].join(' ')}
        onClick={close}
        aria-hidden
      />

      <header
        className={[
          'fixed inset-x-0 top-0 z-50 flex flex-col pt-4',
          'bg-transparent transition-colors duration-300 ease-out',
        ].join(' ')}
      >
        <div
          className={[
            'mx-auto w-full max-w-[1600px] transition-[padding,background-color] duration-500 ease-out',
            scrolled || menuOpen ? 'bg-surface' : 'bg-transparent',
          ].join(' ')}
          style={{
            paddingLeft: barInset,
            paddingRight: barInset,
          }}
        >
          <div className="grid grid-cols-2 items-center px-4 py-4 sm:px-6 lg:grid-cols-3 lg:px-10 lg:py-5">
            {/* LEFT — mark + wordmark */}
            <div className="justify-self-start">
              <Link
                to="/"
                onClick={close}
                className="flex items-center gap-2.5 text-[15px] font-semibold tracking-tight text-fg sm:text-base"
              >
                <BrandMark
                  className="size-7 text-brand sm:size-8"
                  decorative
                />
                <span>Qavelys</span>
              </Link>
            </div>

            {/* CENTER (desktop) / RIGHT (mobile) — Menu toggle */}
            <div className="justify-self-end lg:justify-self-center">
              <button
                type="button"
                onClick={() => setMenuOpen((o) => !o)}
                aria-expanded={menuOpen}
                aria-label={menuOpen ? 'Close' : 'Menu'}
                className="group flex min-h-11 cursor-pointer items-center gap-3 text-xs font-medium uppercase tracking-tight text-fg transition-opacity duration-300 hover:opacity-70 sm:gap-4"
              >
                <span className="relative h-[1em] w-[3.25em] overflow-hidden">
                  <span
                    className="flex flex-col gap-0.5 transition-transform duration-300 ease-out"
                    style={{
                      transform: menuOpen
                        ? 'translateY(calc(-1em - 2px))'
                        : 'translateY(0)',
                    }}
                  >
                    <span className="block h-[1em] leading-none">Menu</span>
                    <span className="block h-[1em] leading-none">Close</span>
                  </span>
                </span>
                <span
                  className="relative flex h-4 w-4 flex-col items-center justify-center"
                  aria-hidden
                >
                  <span
                    className="absolute h-[1.5px] w-full origin-center bg-current transition-transform duration-[250ms] ease-out"
                    style={{
                      transform: menuOpen
                        ? 'rotate(45deg) translateY(0)'
                        : 'rotate(0deg) translateY(-3px)',
                    }}
                  />
                  <span
                    className="absolute h-[1.5px] w-full origin-center bg-current transition-transform duration-[250ms] ease-out"
                    style={{
                      transform: menuOpen
                        ? 'rotate(-45deg) translateY(0)'
                        : 'rotate(0deg) translateY(3px)',
                    }}
                  />
                </span>
              </button>
            </div>

            {/* RIGHT — brand CTA (desktop only), Good Fella headerCta */}
            <div className="hidden justify-self-end lg:block">
              <Link
                to="/studio"
                className="inline-flex items-center justify-center bg-brand px-4 py-2.5 text-sm font-semibold text-white transition-colors duration-200 hover:bg-brand-soft"
              >
                Open studio
              </Link>
            </div>
          </div>
        </div>

        {/* Flyout — links live here, not in the bar */}
        <div
          className={[
            'mx-auto w-full max-w-[1600px] overflow-hidden transition-[grid-template-rows] duration-500 ease-[var(--ease-power3-in-out)]',
            'grid',
            menuOpen ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]',
          ].join(' ')}
          style={{
            paddingLeft: barInset,
            paddingRight: barInset,
          }}
        >
          <div className="min-h-0 overflow-hidden">
            <div
              className={[
                'border-t border-border px-4 py-8 sm:px-6 lg:px-10 lg:py-12',
                scrolled || menuOpen ? 'bg-surface' : 'bg-bg-muted',
              ].join(' ')}
            >
              <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:gap-8">
                <nav
                  className="flex flex-col items-start gap-1 lg:col-span-5"
                  aria-label="Site"
                >
                  {(
                    [
                      { label: 'Studio', path: '/studio' },
                      {
                        label: 'Verified run',
                        path: `/runs/${VERIFIED_PROOF.runId}`,
                      },
                      { label: 'Documentation', path: '/docs' },
                    ] as const
                  ).map((item) => (
                    <button
                      key={item.path}
                      type="button"
                      onClick={() => go(item.path)}
                      className="py-2 text-left text-3xl font-medium tracking-tight text-fg transition-colors duration-300 hover:text-brand sm:text-4xl"
                    >
                      {item.label}
                    </button>
                  ))}
                  <a
                    href={`/judge/${VERIFIED_PROOF.runId}`}
                    onClick={close}
                    className="py-2 text-left text-3xl font-medium tracking-tight text-fg transition-colors duration-300 hover:text-brand sm:text-4xl"
                  >
                    Run report
                  </a>
                </nav>

                <div className="flex flex-col justify-between gap-8 lg:col-span-4 lg:col-start-8">
                  <div className="flex flex-col gap-2">
                    <p className="text-xs font-medium uppercase tracking-widest text-fg-muted">
                      Status
                    </p>
                    {health.status === 'unavailable' ? (
                      <button
                        type="button"
                        onClick={onRetryHealth}
                        className="inline-flex min-h-11 items-start gap-2 text-left text-sm text-fg"
                      >
                        <span
                          className={`mt-1.5 size-2 shrink-0 ${healthColor}`}
                          aria-hidden
                        />
                        <span>
                          {healthLabel}
                          <span className="mt-1 block text-fg-muted">
                            Select to retry
                          </span>
                        </span>
                      </button>
                    ) : (
                      <span className="inline-flex items-start gap-2 text-sm text-fg">
                      <span
                        className={`mt-1.5 size-2 shrink-0 ${healthColor}`}
                        aria-hidden
                      />
                        {healthLabel}
                      </span>
                    )}
                  </div>

                  <div className="flex flex-col gap-3 lg:hidden">
                    <Link
                      to="/studio"
                      onClick={close}
                      className="inline-flex w-fit items-center justify-center bg-brand px-5 py-3 text-sm font-semibold text-white transition-colors duration-200 hover:bg-brand-soft"
                    >
                      Open studio
                    </Link>
                  </div>

                  <p className="font-mono text-xs text-fg-muted">
                    Generate once. Serve from B2.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Spacer so page content is not under fixed header */}
      <div className="h-[72px] sm:h-[80px]" aria-hidden />
    </>
  )
}
