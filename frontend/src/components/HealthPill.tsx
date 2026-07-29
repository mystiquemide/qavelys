import type { HealthState } from '../api/types'

type Props = {
  health: HealthState
  onRetry?: () => void
}

export function HealthPill({ health, onRetry }: Props) {
  // SR-71: no pill chrome on landing health. Dot + short label, hairline optional.
  if (health.status === 'checking') {
    return (
      <span
        className="inline-flex items-center gap-2 text-xs font-medium text-fg-muted"
        role="status"
        aria-live="polite"
      >
        <span className="size-1.5 shrink-0 bg-fg-muted/50" aria-hidden />
        Checking
      </span>
    )
  }

  if (health.status === 'unavailable') {
    return (
      <button
        type="button"
        onClick={onRetry}
        className="inline-flex min-h-11 items-center gap-2 text-xs font-medium text-danger transition-colors duration-200 hover:text-fg"
        title={health.error}
      >
        <span className="size-1.5 shrink-0 bg-danger" aria-hidden />
        Unavailable
      </button>
    )
  }

  const ready =
    health.data.b2.configured &&
    health.data.genblaze.configured &&
    (!health.data.origin.generation_auth_required ||
      health.data.origin.generation_auth_configured)

  return (
    <span
      className={[
        'inline-flex items-center gap-2 text-xs font-medium',
        ready ? 'text-ok' : 'text-fg-muted',
      ].join(' ')}
      role="status"
      title={
        ready
          ? `B2 ${health.data.b2.bucket ?? 'configured'} · origin ready`
          : 'Backend online; some services not configured'
      }
    >
      <span
        className={[
          'size-1.5 shrink-0',
          ready ? 'bg-ok' : 'bg-fg-muted/50',
        ].join(' ')}
        aria-hidden
      />
      {ready ? 'Online' : 'Setup needed'}
    </span>
  )
}
