import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  fetchAsset,
  fetchRun,
  fetchRuns,
  fetchStoredAsset,
  fetchVerify,
} from '../api/client'
import type {
  HealthState,
  OriginHeaders,
  RunListItem,
  RunReceipt,
  VerifyResult,
} from '../api/types'
import { OriginRequestError } from '../api/types'
import { AppShell } from '../components/AppShell'
import { EvidenceRows } from '../components/EvidenceRows'
import { HistoryPanel } from '../components/HistoryPanel'
import { PrimaryButton } from '../components/PrimaryButton'
import { StatusChip } from '../components/StatusChip'
import { VERIFIED_PROOF } from '../config/proof'
import { mintAssetKey, MODE_OPTIONS, type StudioMode } from '../lib/keys'
import { Link } from '../lib/router'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
}

type Phase =
  | 'idle'
  | 'loading-seed'
  | 'ready'
  | 'awaiting-generate'
  | 'generating'
  | 'checking-cache'
  | 'verifying'
  | 'error'

function cacheTone(
  cache: string | null,
): 'brand' | 'ok' | 'danger' | 'neutral' {
  if (cache === 'MISS-GENERATED') return 'brand'
  if (cache === 'HIT') return 'ok'
  return 'neutral'
}

export function Studio({ health, onRetryHealth }: Props) {
  const [generationToken, setGenerationToken] = useState(
    () => window.sessionStorage.getItem('qavelys-generation-token') ?? '',
  )
  const [mode, setMode] = useState<StudioMode>('lifestyle')
  const [assetKey, setAssetKey] = useState(() => mintAssetKey('lifestyle'))
  const [loadedKey, setLoadedKey] = useState<string | null>(null)
  const [phase, setPhase] = useState<Phase>('loading-seed')
  const [message, setMessage] = useState('Loading verified seed asset…')
  const [imageUrl, setImageUrl] = useState<string | null>(null)
  const [headers, setHeaders] = useState<OriginHeaders | null>(null)
  const [receipt, setReceipt] = useState<RunReceipt | null>(null)
  const [verify, setVerify] = useState<VerifyResult | null>(null)
  const [history, setHistory] = useState<RunListItem[]>([])
  const [historyLoading, setHistoryLoading] = useState(true)
  const [historyError, setHistoryError] = useState<string | null>(null)
  const [canRetry, setCanRetry] = useState(false)
  const imageUrlRef = useRef<string | null>(null)

  const busy =
    phase === 'generating' ||
    phase === 'checking-cache' ||
    phase === 'loading-seed' ||
    phase === 'verifying'
  const storageReady =
    health.status === 'online' && health.data.b2.configured
  const authRequired =
    health.status === 'online' &&
    health.data.origin.generation_auth_required
  const authConfigured =
    health.status === 'online' &&
    health.data.origin.generation_auth_configured
  const authReady =
    !authRequired || (authConfigured && generationToken.trim().length > 0)
  const generationReady =
    storageReady &&
    health.status === 'online' &&
    health.data.genblaze.configured &&
    authReady

  const replaceImage = useCallback((blob: Blob | null) => {
    if (imageUrlRef.current) {
      URL.revokeObjectURL(imageUrlRef.current)
      imageUrlRef.current = null
    }
    if (!blob) {
      setImageUrl(null)
      return
    }
    const url = URL.createObjectURL(blob)
    imageUrlRef.current = url
    setImageUrl(url)
  }, [])

  const clearProof = useCallback(() => {
    setHeaders(null)
    setReceipt(null)
    setVerify(null)
    setLoadedKey(null)
    replaceImage(null)
    setCanRetry(false)
  }, [replaceImage])

  useEffect(() => {
    return () => {
      if (imageUrlRef.current) URL.revokeObjectURL(imageUrlRef.current)
    }
  }, [])

  const loadHistory = useCallback(async () => {
    setHistoryLoading(true)
    setHistoryError(null)
    try {
      const data = await fetchRuns(20)
      setHistory(data.runs)
    } catch (err) {
      setHistoryError(
        err instanceof Error ? err.message : 'Could not load history',
      )
    } finally {
      setHistoryLoading(false)
    }
  }, [])

  const loadReceiptBundle = useCallback(async (runId: string) => {
    const [run, verification] = await Promise.all([
      fetchRun(runId),
      fetchVerify(runId),
    ])
    setReceipt(run)
    setVerify(verification)
    return run
  }, [])

  const applyAssetResult = useCallback(
    async (
      key: string,
      result: { blob: Blob; headers: OriginHeaders },
      nextMessage: string,
    ) => {
      replaceImage(result.blob)
      setHeaders(result.headers)
      setAssetKey(key)
      setLoadedKey(key)
      setMessage(nextMessage)
      setCanRetry(false)
      if (result.headers.runId) {
        try {
          setPhase('verifying')
          setMessage(`${nextMessage} Verifying receipt…`)
          await loadReceiptBundle(result.headers.runId)
          setMessage(nextMessage)
        } catch {
          setReceipt(null)
          setVerify(null)
          setMessage(
            `${nextMessage} Receipt verify could not complete; try Open receipt.`,
          )
        }
      }
      setPhase('ready')
      void loadHistory()
    },
    [loadHistory, loadReceiptBundle, replaceImage],
  )

  // Seed verified run on first paint through the read-only B2 route.
  useEffect(() => {
    if (health.status === 'checking') return
    if (health.status === 'unavailable') {
      setPhase('error')
      setMessage(
        'Origin service unavailable. Confirm the API is running, then retry.',
      )
      return
    }
    if (!health.data.b2.configured) {
      setPhase('error')
      setMessage('Backend is running, but B2 storage is not configured.')
      void loadHistory()
      return
    }

    let cancelled = false
    const controller = new AbortController()

    ;(async () => {
      clearProof()
      setPhase('loading-seed')
      setMessage('Loading verified seed asset from B2…')
      try {
        const asset = await fetchStoredAsset(
          VERIFIED_PROOF.assetKey,
          controller.signal,
        )
        if (cancelled) return
        await applyAssetResult(
          VERIFIED_PROOF.assetKey,
          asset,
          'Verified seed loaded. Create a new key to generate, or check this key in B2.',
        )
        setMode('lifestyle')
      } catch (err) {
        if (cancelled || controller.signal.aborted) return
        setPhase('error')
        setMessage(
          err instanceof Error
            ? err.message
            : 'Could not load the verified seed asset.',
        )
        void loadHistory()
      }
    })()

    return () => {
      cancelled = true
      controller.abort()
    }
    // Seed once when health becomes online; clearProof/apply stable enough via refs pattern avoided for simplicity
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [health.status])

  const onModeChange = (next: StudioMode) => {
    if (busy) return
    setMode(next)
    clearProof()
    setAssetKey(mintAssetKey(next))
    setPhase('awaiting-generate')
    setMessage(
      'New unique key ready. Nothing is stored for it yet. Select Generate asset.',
    )
  }

  const onMintKey = () => {
    if (busy) return
    clearProof()
    setAssetKey(mintAssetKey(mode))
    setPhase('awaiting-generate')
    setMessage(
      'New unique key ready. Nothing is stored for it yet. Select Generate asset.',
    )
  }

  const onGenerationTokenChange = (value: string) => {
    setGenerationToken(value)
    if (value) {
      window.sessionStorage.setItem('qavelys-generation-token', value)
    } else {
      window.sessionStorage.removeItem('qavelys-generation-token')
    }
  }

  const runGenerate = async () => {
    if (busy || !generationReady) return
    // Clear previous proof so Generating never sits next to HIT/Verified
    setHeaders(null)
    setReceipt(null)
    setVerify(null)
    setLoadedKey(null)
    replaceImage(null)
    setCanRetry(false)
    setPhase('generating')
    setMessage('Generation may take several seconds. Waiting for the origin…')
    const controller = new AbortController()
    const timer = window.setTimeout(() => controller.abort(), 300_000)
    try {
      const result = await fetchAsset(
        assetKey,
        controller.signal,
        generationToken.trim() || undefined,
      )
      await applyAssetResult(
        assetKey,
        result,
        result.headers.cache === 'HIT'
          ? 'B2 already had this key. Served without regenerating.'
          : 'Generated, validated, and stored. Check cache to confirm HIT.',
      )
    } catch (err) {
      setPhase('error')
      setCanRetry(true)
      if (err instanceof OriginRequestError) {
        setHeaders(err.headers)
        setMessage(err.message)
        if (err.headers.runId) {
          try {
            await loadReceiptBundle(err.headers.runId)
            setPhase('error')
          } catch {
            /* keep error message */
          }
        }
      } else if (err instanceof Error && err.name === 'AbortError') {
        setMessage('Request timed out. You can retry generation.')
      } else {
        setMessage(err instanceof Error ? err.message : 'Request failed.')
      }
      void loadHistory()
    } finally {
      window.clearTimeout(timer)
    }
  }

  const onCheckCache = async () => {
    if (busy || !assetKey || !storageReady || loadedKey !== assetKey) return
    // Only check cache for a key we intend to query; do not leave foreign proof attached
    setPhase('checking-cache')
    setMessage('Requesting the same key again…')
    try {
      const result = await fetchStoredAsset(assetKey)
      await applyAssetResult(
        assetKey,
        result,
        result.headers.cache === 'HIT'
          ? 'B2 HIT. Served from storage without generation.'
          : `Cache reported ${result.headers.cache ?? 'unknown'}.`,
      )
    } catch (err) {
      setPhase('error')
      setCanRetry(true)
      setMessage(err instanceof Error ? err.message : 'Cache check failed.')
    }
  }

  const onLoadHistoryRun = async (run: RunListItem) => {
    if (busy) return
    clearProof()
    setPhase('loading-seed')
    setMessage('Loading run…')
    try {
      setPhase('verifying')
      const rec = await loadReceiptBundle(run.run_id)
      const key = rec.asset_key || run.asset_key
      if (rec.status === 'completed' && key) {
        const asset = await fetchStoredAsset(key)
        await applyAssetResult(key, asset, `Loaded run ${run.run_id}.`)
      } else {
        setReceipt(rec)
        setPhase('ready')
        setMessage(
          rec.status === 'failed'
            ? `Failed run loaded: ${rec.error_type ?? 'generation failed'}. No generation was retried.`
            : 'Receipt loaded. No stored asset is attached to this run.',
        )
      }
    } catch (err) {
      setPhase('error')
      setMessage(err instanceof Error ? err.message : 'Could not load run.')
    }
  }

  const evidenceRows = useMemo(() => {
    if (!headers && !receipt) {
      return [
        {
          label: 'Status',
          value:
            phase === 'awaiting-generate'
              ? 'Key minted. Not requested yet.'
              : phase === 'generating'
                ? 'Generating…'
                : 'No result for this key yet.',
          mono: true,
        },
        { label: 'Asset key', value: assetKey, mono: true },
      ]
    }

    const rows = [
      { label: 'Cache', value: headers?.cache ?? 'n/a', mono: true },
      {
        label: 'Run ID',
        value: headers?.runId ?? receipt?.run_id ?? 'n/a',
        mono: true,
      },
      {
        label: 'Provider',
        value: headers?.provider ?? receipt?.genblaze?.provider ?? 'n/a',
        mono: true,
      },
      {
        label: 'Model',
        value: headers?.model ?? receipt?.genblaze?.model ?? 'n/a',
        mono: true,
      },
      {
        label: 'Winner',
        value:
          headers?.winner ??
          receipt?.quality_gate?.winner_candidate_id ??
          'n/a',
        mono: true,
      },
      {
        label: 'Rejects',
        value:
          headers?.rejectCount ??
          (receipt?.quality_gate?.rejected
            ? String(receipt.quality_gate.rejected.length)
            : 'n/a'),
        mono: true,
      },
      {
        label: 'SHA-256',
        value: headers?.sha256 ?? receipt?.hashes?.asset_sha256 ?? 'n/a',
        mono: true,
      },
    ]
    if (receipt?.b2?.final_key) {
      rows.push({
        label: 'Final key',
        value: receipt.b2.final_key,
        mono: true,
      })
    }
    return rows
  }, [headers, receipt, phase, assetKey])

  const timeline = useMemo(() => {
    const hasResult = Boolean(headers?.cache)
    const steps = [
      {
        id: 'request',
        label: hasResult || phase === 'generating' ? 'Requested' : 'Not requested',
        done: hasResult || phase === 'generating' || phase === 'checking-cache',
      },
      {
        id: 'result',
        label:
          headers?.cache === 'HIT'
            ? 'Loaded from B2'
            : headers?.cache === 'MISS-GENERATED'
              ? 'Generated'
              : phase === 'generating'
                ? 'Generating…'
                : 'Awaiting result',
        done: hasResult,
      },
      {
        id: 'store',
        label: receipt?.b2?.final_key
          ? 'Stored'
          : hasResult
            ? 'Stored (pending detail)'
            : 'Not stored',
        done: Boolean(receipt?.b2?.final_key || headers?.cache),
      },
      {
        id: 'verify',
        label:
          phase === 'verifying'
            ? 'Verifying…'
            : verify?.verified
              ? 'Verified'
              : verify
                ? 'Verification failed'
                : hasResult
                  ? 'Verify pending'
                  : 'Not verified',
        done: Boolean(verify),
      },
    ]
    return steps
  }, [headers, receipt, verify, phase])

  return (
    <AppShell health={health} onRetryHealth={onRetryHealth} variant="product">
      <div className="flex flex-col gap-10 pb-16" data-testid="studio-page">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.2em] text-fg-muted">
              Origin studio
            </p>
            <h1 className="mt-1 text-3xl font-medium tracking-tight">
              Request. Miss. Store. Hit.
            </h1>
            <p
              className="mt-2 max-w-xl text-sm text-fg-muted"
              data-testid="studio-message"
              aria-live="polite"
            >
              {message}
            </p>
          </div>
          <div
            className="flex flex-wrap items-center gap-2"
            data-testid="studio-chips"
          >
            {phase === 'generating' && (
              <StatusChip label="Generating" tone="brand" />
            )}
            {phase === 'verifying' && (
              <StatusChip label="Verifying" tone="neutral" />
            )}
            {phase === 'awaiting-generate' && (
              <StatusChip label="Ready to generate" tone="neutral" />
            )}
            {headers?.cache && phase !== 'generating' && (
              <StatusChip
                label={headers.cache}
                tone={cacheTone(headers.cache)}
              />
            )}
            {verify && phase !== 'generating' && phase !== 'verifying' && (
              <StatusChip
                label={verify.verified ? 'Verified' : 'Verify failed'}
                tone={verify.verified ? 'ok' : 'danger'}
              />
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div
              className="relative aspect-[16/10] w-full overflow-hidden border-y border-border bg-surface"
              data-testid="studio-stage"
            >
              {imageUrl ? (
                <img
                  src={imageUrl}
                  alt={loadedKey ?? 'Loaded origin asset'}
                  className="size-full object-cover"
                  data-testid="studio-image"
                />
              ) : (
                <div className="flex size-full flex-col justify-end gap-2 p-5">
                  <p className="font-mono text-[11px] break-all text-fg-muted">
                    {assetKey}
                  </p>
                  <p className="text-sm text-fg-muted">
                    {phase === 'generating'
                      ? 'Waiting for the origin…'
                      : phase === 'loading-seed'
                        ? 'Loading asset…'
                        : phase === 'awaiting-generate'
                          ? 'Key is ready. No image exists until you generate it.'
                          : 'No asset loaded yet.'}
                  </p>
                </div>
              )}
              {(phase === 'generating' || phase === 'checking-cache') && (
                <div className="pointer-events-none absolute inset-0 border-2 border-brand/40" />
              )}
            </div>
            <p
              className="mt-3 font-mono text-[11px] break-all text-fg-muted"
              data-testid="studio-stage-key"
            >
              {imageUrl && loadedKey
                ? `Loaded: ${loadedKey}`
                : `Pending key: ${assetKey}`}
              {imageUrl && loadedKey && loadedKey !== assetKey
                ? ` · Composer: ${assetKey}`
                : ''}
            </p>
          </div>

          <div className="flex flex-col gap-8 lg:col-span-5">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-fg-muted">
                Mode
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {MODE_OPTIONS.map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    disabled={busy}
                    onClick={() => onModeChange(opt.id)}
                    className={[
                      'min-h-11 border px-3 py-2 text-sm font-medium transition-colors',
                      mode === opt.id
                        ? 'border-brand bg-brand text-white'
                        : 'border-border text-fg hover:border-fg/30',
                      busy ? 'opacity-50' : '',
                    ].join(' ')}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between gap-3">
                <p className="text-xs font-medium uppercase tracking-wider text-fg-muted">
                  Asset key
                </p>
                <button
                  type="button"
                  disabled={busy}
                  onClick={onMintKey}
                  data-testid="mint-key-btn"
                  className="inline-flex min-h-11 items-center text-xs font-medium text-brand hover:text-brand-soft disabled:opacity-50"
                >
                  Create new key
                </button>
              </div>
              <p
                className="mt-2 border border-border bg-bg-muted px-3 py-2 font-mono text-xs break-all text-fg"
                data-testid="composer-key"
              >
                {assetKey}
              </p>
            </div>

            {authRequired && (
              <div>
                <label
                  htmlFor="generation-access-code"
                  className="text-xs font-medium uppercase tracking-wider text-fg-muted"
                >
                  Generation access
                </label>
                <input
                  id="generation-access-code"
                  name="generation-access-code"
                  type="password"
                  value={generationToken}
                  onChange={(event) =>
                    onGenerationTokenChange(event.target.value)
                  }
                  autoComplete="current-password"
                  placeholder={
                    authConfigured
                      ? 'Access code'
                      : 'Server access is not configured'
                  }
                  disabled={busy || !authConfigured}
                  className="mt-2 min-h-11 w-full border border-border bg-bg-muted px-3 py-2 font-mono text-xs text-fg outline-none transition-colors placeholder:text-fg-muted focus:border-brand disabled:opacity-50"
                  data-testid="generation-access-code"
                />
                <p className="mt-2 text-xs text-fg-muted">
                  Generation uses provider quota. The access code stays in this
                  browser tab.
                </p>
              </div>
            )}

            <div className="flex flex-wrap gap-3">
              <PrimaryButton
                onClick={runGenerate}
                disabled={busy || !generationReady}
                data-testid="generate-btn"
              >
                {phase === 'generating' ? 'Generating…' : 'Generate asset'}
              </PrimaryButton>
              <button
                type="button"
                data-testid="check-cache-btn"
                disabled={
                  busy ||
                  !storageReady ||
                  !assetKey ||
                  loadedKey !== assetKey
                }
                onClick={onCheckCache}
                className="min-h-11 border border-border px-5 py-3 text-sm font-semibold text-fg transition-colors hover:border-fg/40 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {phase === 'checking-cache' ? 'Checking…' : 'Check B2 cache'}
              </button>
              {canRetry && phase === 'error' && (
                <button
                  type="button"
                  data-testid="retry-btn"
                  disabled={!generationReady}
                  onClick={runGenerate}
                  className="border border-brand/40 bg-brand/10 px-5 py-3 text-sm font-semibold text-brand transition-colors hover:bg-brand/15 disabled:opacity-50"
                >
                  Retry generate
                </button>
              )}
            </div>

            {(headers?.runId || receipt?.run_id) && phase !== 'awaiting-generate' && (
              <div className="flex flex-wrap gap-4 text-sm">
                <Link
                  to={`/runs/${headers?.runId ?? receipt?.run_id}`}
                  className="inline-flex min-h-11 items-center font-medium text-brand hover:text-brand-soft"
                >
                  Open receipt
                </Link>
                <a
                  href={`/reports/${headers?.runId ?? receipt?.run_id}`}
                  className="inline-flex min-h-11 items-center font-medium text-fg-muted hover:text-fg"
                >
                  Open run report
                </a>
              </div>
            )}

            <div>
              <p className="mb-2 text-xs font-medium uppercase tracking-wider text-fg-muted">
                Timeline
              </p>
              <ol className="flex flex-col gap-2">
                {timeline.map((step) => (
                  <li
                    key={step.id}
                    className={[
                      'font-mono text-xs',
                      step.done ? 'text-fg' : 'text-fg-muted',
                    ].join(' ')}
                  >
                    {step.done ? '●' : '○'} {step.label}
                  </li>
                ))}
              </ol>
            </div>

            <div>
              <p className="mb-2 text-xs font-medium uppercase tracking-wider text-fg-muted">
                Evidence
              </p>
              <EvidenceRows rows={evidenceRows} />
            </div>

            {verify && phase !== 'generating' && phase !== 'awaiting-generate' && (
              <div>
                <p className="mb-2 text-xs font-medium uppercase tracking-wider text-fg-muted">
                  Integrity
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
          </div>
        </div>

        <HistoryPanel
          runs={history}
          loading={historyLoading}
          error={historyError}
          onSelect={onLoadHistoryRun}
          onRefresh={loadHistory}
        />
      </div>
    </AppShell>
  )
}
