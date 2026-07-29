import type { RunListItem } from '../api/types'
import { Link } from '../lib/router'
import { StatusChip } from './StatusChip'

type Props = {
  runs: RunListItem[]
  loading: boolean
  error: string | null
  onSelect?: (run: RunListItem) => void
  onRefresh?: () => void
}

export function HistoryPanel({
  runs,
  loading,
  error,
  onSelect,
  onRefresh,
}: Props) {
  return (
    <section
      aria-labelledby="history-heading"
      className="border-t border-border pt-8"
    >
      <div className="mb-4 flex items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-fg-muted">
            History
          </p>
          <h2
            id="history-heading"
            className="mt-1 text-xl font-medium tracking-tight"
          >
            Recent runs
          </h2>
        </div>
        {onRefresh && (
          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex min-h-11 items-center text-sm font-medium text-fg-muted transition-colors hover:text-fg"
          >
            Refresh
          </button>
        )}
      </div>

      {loading && (
        <p className="text-sm text-fg-muted" role="status">
          Loading run history…
        </p>
      )}
      {error && <p className="text-sm text-danger">{error}</p>}
      {!loading && !error && runs.length === 0 && (
        <p className="text-sm text-fg-muted">
          No runs yet. Generate an asset to create the first receipt.
        </p>
      )}

      <ul className="border-t border-border">
        {runs.map((run) => (
          <li
            key={run.run_id}
            className="flex flex-col gap-2 border-b border-border py-3 sm:flex-row sm:items-center sm:justify-between"
          >
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <StatusChip
                  label={run.status || 'unknown'}
                  tone={
                    run.status === 'completed'
                      ? 'ok'
                      : run.status === 'failed'
                        ? 'danger'
                        : 'neutral'
                  }
                />
                <span className="font-mono text-xs break-all text-fg">
                  {run.asset_key || run.run_id}
                </span>
              </div>
              <p className="mt-1 font-mono text-[11px] text-fg-muted">
                {run.provider || 'n/a'}
                {run.model ? ` · ${run.model}` : ''}
                {run.status === 'failed' && run.error_type
                  ? ` · ${run.error_type}`
                  : ''}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-3 text-sm">
              {onSelect && (
                <button
                  type="button"
                  onClick={() => onSelect(run)}
                  className="inline-flex min-h-11 min-w-11 items-center font-medium text-brand hover:text-brand-soft"
                >
                  Load
                </button>
              )}
              <Link
                to={`/runs/${run.run_id}`}
                className="inline-flex min-h-11 items-center font-medium text-fg-muted hover:text-fg"
              >
                Receipt
              </Link>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
