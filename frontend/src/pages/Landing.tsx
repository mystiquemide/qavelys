import { LandingFooterCta } from '../components/LandingFooterCta'
import { LandingHeader } from '../components/LandingHeader'
import { LandingHero } from '../components/LandingHero'
import { LandingHowItWorks } from '../components/LandingHowItWorks'
import { LandingProofStrip } from '../components/LandingProofStrip'
import type { HealthState } from '../api/types'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
}

/**
 * Product landing composition.
 * L1–L5 approved. L6 full-page review complete.
 */
export function Landing({ health, onRetryHealth }: Props) {
  return (
    <div className="min-h-screen bg-bg text-fg" data-testid="landing-page">
      <a
        href="#main-content"
        className="fixed left-4 top-3 z-[100] -translate-y-20 bg-fg px-4 py-2 text-sm font-semibold text-bg transition-transform focus:translate-y-0"
      >
        Skip to main content
      </a>
      <LandingHeader health={health} onRetryHealth={onRetryHealth} />
      <main
        id="main-content"
        tabIndex={-1}
        className="mx-auto w-full max-w-[1600px] px-4 sm:px-6 lg:px-10"
      >
        <LandingHero health={health} />
        <LandingHowItWorks />
        <LandingProofStrip />
      </main>
      <LandingFooterCta />
    </div>
  )
}
