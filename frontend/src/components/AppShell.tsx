import type { ReactNode } from 'react'
import type { HealthState } from '../api/types'
import { Link, NavLink } from '../lib/router'
import { usePathname } from '../lib/router-state'
import { BrandMark } from './BrandMark'
import { HealthPill } from './HealthPill'
import { SiteFooter } from './SiteFooter'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
  children: ReactNode
  /** Landing uses open editorial nav. Product keeps studio chrome. */
  variant?: 'landing' | 'product'
}

const navClass = ({ isActive }: { isActive: boolean }) =>
  [
    'inline-flex min-h-11 items-center text-sm font-medium transition-colors duration-200',
    isActive ? 'text-fg' : 'text-fg-muted hover:text-fg',
  ].join(' ')

/**
 * Landing navigation variant.
 * Exact intent: open canvas header, wordmark left, Studio link, health right.
 * No tagline under logo on landing (reduces crowd). No product path chip.
 * Do not touch product variant beyond shared structure.
 */
export function AppShell({
  health,
  onRetryHealth,
  children,
  variant = 'product',
}: Props) {
  const isLanding = variant === 'landing'
  const pathname = usePathname().split('?')[0]

  return (
    <div className="flex min-h-screen flex-col bg-bg text-fg">
      <a
        href="#main-content"
        className="fixed left-4 top-3 z-[100] -translate-y-20 bg-fg px-4 py-2 text-sm font-semibold text-bg transition-transform focus:translate-y-0"
      >
        Skip to main content
      </a>
      <header className={isLanding ? '' : 'border-b border-border'}>
        <div
          className={[
            'mx-auto flex w-full max-w-[1600px] items-center justify-between gap-6',
            'px-4 py-5 sm:px-6 lg:px-10',
            isLanding ? 'pt-6 sm:pt-8' : 'py-4',
          ].join(' ')}
        >
          <div className="flex min-w-0 items-center gap-8 sm:gap-10">
            <Link
              to="/"
              className="flex min-h-11 min-w-0 shrink-0 items-center gap-2.5"
            >
              <BrandMark
                className="size-7 shrink-0 text-brand sm:size-8"
                decorative
              />
              <span className="min-w-0">
                <span className="block text-[15px] font-semibold tracking-tight text-fg sm:text-base">
                  Qavelys
                </span>
                {!isLanding && (
                  <span
                    className="hidden text-xs text-fg-muted sm:block"
                    aria-hidden
                  >
                    Generate once. Serve from B2.
                  </span>
                )}
              </span>
            </Link>

            <nav
              className="flex items-center gap-5 sm:gap-6"
              aria-label="Primary"
            >
              {isLanding ? (
                <NavLink to="/studio" className={navClass}>
                  Studio
                </NavLink>
              ) : (
                <>
                  <NavLink to="/" end className={navClass}>
                    Home
                  </NavLink>
                  <NavLink to="/studio" className={navClass}>
                    Studio
                  </NavLink>
                  <NavLink to="/demo" className={navClass}>
                    Demo
                  </NavLink>
                  <NavLink
                    to="/docs"
                    className={navClass}
                  >
                    Docs
                  </NavLink>
                </>
              )}
            </nav>
          </div>

          <div className="flex shrink-0 items-center gap-3">
            {!isLanding && (
              <span className="hidden font-mono text-[11px] text-fg-muted md:inline">
                {pathname.startsWith('/runs/') ? '/runs' : pathname}
              </span>
            )}
            <HealthPill health={health} onRetry={onRetryHealth} />
          </div>
        </div>

        {isLanding && (
          <div
            className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-10"
            aria-hidden
          >
            <div className="h-px w-full bg-border" />
          </div>
        )}
      </header>

      <main
        id="main-content"
        tabIndex={-1}
        className={[
          'mx-auto w-full max-w-[1600px] flex-1',
          'px-4 sm:px-6 lg:px-10',
          isLanding ? 'pt-0 pb-0' : 'py-8',
        ].join(' ')}
      >
        {children}
      </main>
      {!isLanding && <SiteFooter />}
    </div>
  )
}
