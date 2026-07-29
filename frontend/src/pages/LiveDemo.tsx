import { ImageOff } from 'lucide-react'
import { useState } from 'react'
import type { HealthState } from '../api/types'
import { AppShell } from '../components/AppShell'
import { storedAssetUrl, shortSha } from '../config/proof'
import { Link } from '../lib/router'

type Props = {
  health: HealthState
  onRetryHealth?: () => void
}

type DemoAsset = {
  key: string
  label: string
  caption: string
  runId?: string
}

// Every key below is a real completed object in Backblaze B2, served through
// the read-only /api/assets route. Nothing here generates or spends quota.
const HERO: DemoAsset = {
  key: 'demo/render-production-20260729T204614Z-eb4332ab.png',
  label: 'hero.png',
  caption: 'Storefront hero',
  runId: '9f7a1fb0-03c5-4e37-9976-125545cc83a4',
}

const CARDS: DemoAsset[] = [
  {
    key: 'demo/curl-e2e-fixed-20260729112509.png',
    label: 'product/01.png',
    caption: 'Featured product',
    runId: '3a6e355e-84ee-4049-9a51-96962a5b11b7',
  },
  {
    key: 'demo/session-20260729-141035-gnc3rv.png',
    label: 'product/02.png',
    caption: 'Collection tile',
  },
  {
    key: 'demo/task5-07d33a84f4004a148978f322933c899b.png',
    label: 'product/03.png',
    caption: 'Editorial banner',
  },
  {
    key: 'demo/task5-450e921ef62040f8bcf15df24bf39c95.png',
    label: 'product/04.png',
    caption: 'Lifestyle shot',
  },
]

type LoadState = 'loading' | 'loaded' | 'error'

function AssetFrame({
  asset,
  originOn,
  aspect,
}: {
  asset: DemoAsset
  originOn: boolean
  aspect: string
}) {
  const [state, setState] = useState<LoadState>('loading')

  return (
    <figure className="min-w-0">
      <div
        className={[
          'relative overflow-hidden rounded-lg border',
          aspect,
          originOn ? 'border-border bg-surface' : 'border-dashed border-border bg-bg-muted',
        ].join(' ')}
      >
        {originOn ? (
          <>
            <img
              src={storedAssetUrl(asset.key)}
              alt={asset.caption}
              loading="lazy"
              onLoad={() => setState('loaded')}
              onError={() => setState('error')}
              className={[
                'h-full w-full object-cover transition-opacity duration-500',
                state === 'loaded' ? 'opacity-100' : 'opacity-0',
              ].join(' ')}
            />
            {state !== 'loaded' && (
              <div className="absolute inset-0 flex items-center justify-center px-3 text-center">
                <span className="font-mono text-[11px] text-fg-muted">
                  {state === 'error'
                    ? 'storage warming up, reload in a few seconds'
                    : 'fetching from B2…'}
                </span>
              </div>
            )}
            {state === 'loaded' && (
              <span className="absolute left-2 top-2 inline-flex items-center gap-1 rounded-md bg-ok px-2 py-1 font-mono text-[10px] font-semibold text-white">
                B2 HIT
              </span>
            )}
          </>
        ) : (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 px-3 text-center">
            <ImageOff aria-hidden className="size-6 text-fg-muted" />
            <span className="font-mono text-[11px] text-danger">
              MISS · not in storage
            </span>
          </div>
        )}
      </div>
      <figcaption className="mt-2 flex items-center justify-between gap-2">
        <span className="min-w-0 truncate text-xs text-fg-muted">
          {asset.caption}
        </span>
        <span className="shrink-0 font-mono text-[10px] text-fg-muted">
          {asset.label}
        </span>
      </figcaption>
    </figure>
  )
}

export function LiveDemo({ health, onRetryHealth }: Props) {
  const [originOn, setOriginOn] = useState(false)

  return (
    <AppShell health={health} onRetryHealth={onRetryHealth}>
      <div className="mx-auto max-w-5xl">
        <header className="border-b border-border pb-8">
          <p className="font-mono text-xs uppercase tracking-[0.18em] text-brand">
            Live consuming app
          </p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight text-fg sm:text-4xl">
            Your app, before and after Qavelys
          </h1>
          <p className="mt-4 max-w-2xl text-base text-fg-muted">
            This is a plain product page. Its images are addressed by key, the
            same way any app references media. Flip the origin off and the keys
            do not exist, so the page breaks. Flip it on and every key resolves
            from a real object in Backblaze B2. No generation runs here, these
            are stored hits.
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-4">
            <button
              type="button"
              onClick={() => setOriginOn((value) => !value)}
              aria-pressed={originOn}
              className={[
                'inline-flex min-h-11 items-center gap-3 rounded-lg border px-4 text-sm font-semibold transition-colors',
                originOn
                  ? 'border-transparent bg-brand text-white'
                  : 'border-border bg-bg-muted text-fg hover:border-fg/30',
              ].join(' ')}
            >
              <span
                aria-hidden
                className={[
                  'inline-block size-2.5 rounded-full',
                  originOn ? 'bg-white' : 'bg-danger',
                ].join(' ')}
              />
              Origin: {originOn ? 'ON' : 'OFF'}
            </button>
            <span className="font-mono text-xs text-fg-muted">
              {originOn
                ? 'images resolving through /api/assets/{key}'
                : 'toggle to point the page at Qavelys'}
            </span>
          </div>
        </header>

        {/* Mock storefront */}
        <section aria-label="Demo storefront" className="py-10">
          <AssetFrame asset={HERO} originOn={originOn} aspect="aspect-[16/7]" />
          <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
            {CARDS.map((asset) => (
              <AssetFrame
                key={asset.key}
                asset={asset}
                originOn={originOn}
                aspect="aspect-[3/4]"
              />
            ))}
          </div>
        </section>

        {/* Drop-in explainer */}
        <section className="grid gap-8 border-t border-border py-10 md:grid-cols-2">
          <div>
            <h2 className="text-lg font-semibold text-fg">The only change</h2>
            <p className="mt-3 text-sm text-fg-muted">
              You do not call an SDK or wait on a job. You point an image tag at
              the origin. A missing key generates once behind auth, then serves
              from B2 forever.
            </p>
            <pre className="mt-4 overflow-x-auto rounded-lg border border-border bg-bg-muted p-4 font-mono text-xs text-fg">
              <code>{`<img
  src="https://qavelys.onrender.com/api/assets/product/01.png"
  alt="Featured product"
/>`}</code>
            </pre>
          </div>
          <div>
            <h2 className="text-lg font-semibold text-fg">Every pixel is provable</h2>
            <p className="mt-3 text-sm text-fg-muted">
              The featured images above are real production runs. Each one has a
              canonical receipt in B2 with the provider, model, and a SHA-256 you
              can recompute.
            </p>
            <dl className="mt-4 space-y-2 text-sm">
              <div className="flex items-center justify-between gap-3 border-b border-border pb-2">
                <dt className="text-fg-muted">Verified run</dt>
                <dd className="font-mono text-xs text-fg">
                  {shortSha(HERO.runId ?? '', 8, 4)}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-3">
                <dt className="text-fg-muted">Provider · model</dt>
                <dd className="font-mono text-xs text-fg">nvidia · flux.2-klein-4b</dd>
              </div>
            </dl>
            <div className="mt-5 flex flex-wrap gap-4 text-sm">
              {HERO.runId && (
                <Link
                  to={`/runs/${HERO.runId}`}
                  className="font-medium text-brand underline-offset-4 hover:underline"
                >
                  Inspect the receipt
                </Link>
              )}
              <Link
                to="/studio"
                className="font-medium text-brand underline-offset-4 hover:underline"
              >
                Run a fresh key in Studio
              </Link>
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  )
}
