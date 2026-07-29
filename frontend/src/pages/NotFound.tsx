import type { HealthState } from '../api/types'
import { AppShell } from '../components/AppShell'
import { PrimaryButton } from '../components/PrimaryButton'
import { TextLink } from '../components/TextLink'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
}

export function NotFound({ health, onRetryHealth }: Props) {
  return (
    <AppShell health={health} onRetryHealth={onRetryHealth}>
      <div className="mx-auto flex max-w-2xl flex-col items-start gap-5 py-16 sm:py-24">
        <p className="text-xs font-semibold uppercase tracking-wider text-brand">
          Page not found
        </p>
        <h1 className="text-4xl font-semibold sm:text-5xl">
          This route doesn’t exist.
        </h1>
        <p className="max-w-xl text-fg-muted">
          Check the address, return to the studio, or open the documentation.
        </p>
        <div className="flex flex-wrap items-center gap-5">
          <PrimaryButton to="/studio">Open studio</PrimaryButton>
          <TextLink to="/docs">Browse documentation</TextLink>
        </div>
      </div>
    </AppShell>
  )
}
