import { useEffect, useState } from 'react'
import { fetchRun, fetchStoredAsset, fetchVerify } from '../api/client'
import type { HealthState, RunReceipt, VerifyResult } from '../api/types'
import { AppShell } from '../components/AppShell'
import { EvidenceRows } from '../components/EvidenceRows'
import { StatusChip } from '../components/StatusChip'
import { Link } from '../lib/router'

type Props = {
  runId: string
  health: HealthState
  onRetryHealth?: () => void
}

export function Receipt({ runId, health, onRetryHealth }: Props) {
  const [receipt, setReceipt] = useState<RunReceipt | null>(null)
  const [verify, setVerify] = useState<VerifyResult | null>(null)
  const [imageUrl, setImageUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!runId) {
      setError('Missing run id.')
      setLoading(false)
      return
    }

    let cancelled = false
    let objectUrl: string | null = null
    const controller = new AbortController()

    ;(async () => {
      setLoading(true)
      setError(null)
      setImageUrl(null)
      try {
        const [run, verification] = await Promise.all([
          fetchRun(runId, controller.signal),
          fetchVerify(runId, controller.signal),
        ])
        if (cancelled) return
        setReceipt(run)
        setVerify(verification)
        setLoading(false)

        if (run.status === 'completed' && run.asset_key) {
          try {
            const asset = await fetchStoredAsset(
              run.asset_key,
              controller.signal,
            )
            if (cancelled) return
            objectUrl = URL.createObjectURL(asset.blob)
            setImageUrl(objectUrl)
          } catch {
            // Receipt still useful without image
          }
        }
      } catch (err) {
        if (cancelled || controller.signal.aborted) return
        setError(err instanceof Error ? err.message : 'Could not load receipt.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()

    return () => {
      cancelled = true
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [runId])

  const rows = receipt
    ? [
        { label: 'Status', value: receipt.status, mono: true },
        { label: 'Asset key', value: receipt.asset_key ?? 'n/a', mono: true },
        {
          label: 'Provider',
          value: receipt.genblaze?.provider ?? 'n/a',
          mono: true,
        },
        { label: 'Model', value: receipt.genblaze?.model ?? 'n/a', mono: true },
        {
          label: 'Winner',
          value: receipt.quality_gate?.winner_candidate_id ?? 'n/a',
          mono: true,
        },
        {
          label: 'Rejects',
          value: String(receipt.quality_gate?.rejected?.length ?? 0),
          mono: true,
        },
        {
          label: 'Final key',
          value: receipt.b2?.final_key ?? 'n/a',
          mono: true,
        },
        {
          label: 'Receipt key',
          value: receipt.b2?.receipt_key ?? 'n/a',
          mono: true,
        },
        {
          label: 'Manifest',
          value: receipt.genblaze?.manifest_key ?? 'n/a',
          mono: true,
        },
        {
          label: 'Asset SHA-256',
          value: receipt.hashes?.asset_sha256 ?? 'n/a',
          mono: true,
        },
        {
          label: 'Error',
          value: receipt.error_type
            ? `${receipt.error_type}${receipt.error_message ? `: ${receipt.error_message}` : ''}`
            : 'n/a',
          mono: true,
        },
      ]
    : []

  return (
    <AppShell health={health} onRetryHealth={onRetryHealth} variant="product">
      <div className="mx-auto flex max-w-3xl flex-col gap-8 pb-16">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-fg-muted">
              Run receipt
            </p>
            <h1 className="mt-1 text-3xl font-medium tracking-tight">
              Lineage and integrity
            </h1>
            <p className="mt-2 font-mono text-xs break-all text-fg-muted">
              {runId}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {receipt && (
              <StatusChip
                label={receipt.status}
                tone={
                  receipt.status === 'completed'
                    ? 'ok'
                    : receipt.status === 'failed'
                      ? 'danger'
                      : 'neutral'
                }
              />
            )}
            {verify && (
              <StatusChip
                label={verify.verified ? 'Verified' : 'Verify failed'}
                tone={verify.verified ? 'ok' : 'danger'}
              />
            )}
          </div>
        </div>

        {loading && (
          <p className="text-sm text-fg-muted" role="status">
            Loading receipt…
          </p>
        )}
        {error && (
          <p className="text-sm text-danger" role="alert">
            {error} Return to the studio and choose another run.
          </p>
        )}

        {imageUrl && (
          <div className="aspect-[16/10] overflow-hidden border-y border-border bg-surface">
            <img
              src={imageUrl}
              alt={receipt?.asset_key ?? 'Final asset'}
              className="size-full object-cover"
            />
          </div>
        )}

        {receipt && <EvidenceRows rows={rows} />}

        {verify && (
          <div>
            <p className="mb-2 text-xs font-medium uppercase tracking-wider text-fg-muted">
              Integrity checks
            </p>
            <ul className="border-t border-border">
              {Object.entries(verify.checks).map(([name, ok]) => (
                <li
                  key={name}
                  className="flex items-center justify-between border-b border-border py-2 font-mono text-xs"
                >
                  <span className="text-fg-muted">{name}</span>
                  <span className={ok ? 'text-ok' : 'text-danger'}>
                    {ok ? 'pass' : 'fail'}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap gap-4 text-sm">
          <Link
            to="/studio"
            className="inline-flex min-h-11 items-center font-medium text-brand hover:text-brand-soft"
          >
            Back to studio
          </Link>
          {runId && (
            <a
              href={`/reports/${runId}`}
              className="inline-flex min-h-11 items-center font-medium text-fg-muted hover:text-fg"
            >
              Open run report
            </a>
          )}
        </div>
      </div>
    </AppShell>
  )
}
