import { shortSha, VERIFIED_PROOF } from '../config/proof'
import { TextLink } from './TextLink'

function ProofRow({
  label,
  value,
  mono = false,
}: {
  label: string
  value: string
  mono?: boolean
}) {
  return (
    <div className="grid grid-cols-1 gap-1 border-b border-border py-3 sm:grid-cols-[160px_1fr] sm:items-baseline sm:gap-6">
      <dt className="text-xs font-medium uppercase tracking-wider text-fg-muted">
        {label}
      </dt>
      <dd
        className={[
          'min-w-0 text-sm text-fg break-all',
          mono ? 'font-mono text-[13px]' : '',
        ].join(' ')}
      >
        {value}
      </dd>
    </div>
  )
}

/**
 * L4 Proof strip — SR-71 section only.
 *
 * Real verified-run facts from the handoff seed (no invented metrics).
 * Open hairline rows, no cards.
 * Do not touch L1–L3.
 */
export function LandingProofStrip() {
  return (
    <section
      className="border-t border-border py-16 lg:py-24"
      aria-labelledby="proof-heading"
    >
      <div className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between sm:gap-8">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-fg-muted">
            Verified run
          </p>
          <h2
            id="proof-heading"
            className="mt-2 text-3xl font-medium tracking-tight text-fg sm:text-4xl"
          >
            Real receipt. Real hashes.
          </h2>
        </div>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
          <TextLink to={`/runs/${VERIFIED_PROOF.runId}`}>Open receipt</TextLink>
          <TextLink href={`/judge/${VERIFIED_PROOF.runId}`}>
            Open run report
          </TextLink>
        </div>
      </div>

      <dl className="border-t border-border">
        <ProofRow label="Asset key" value={VERIFIED_PROOF.assetKey} mono />
        <ProofRow label="Run ID" value={VERIFIED_PROOF.runId} mono />
        <ProofRow
          label="First request"
          value={VERIFIED_PROOF.firstRequest}
          mono
        />
        <ProofRow
          label="Second request"
          value={VERIFIED_PROOF.secondRequest}
          mono
        />
        <ProofRow
          label="Provider"
          value={`${VERIFIED_PROOF.provider} · ${VERIFIED_PROOF.model}`}
          mono
        />
        <ProofRow
          label="Winner"
          value={`${VERIFIED_PROOF.winner} · ${VERIFIED_PROOF.rejectCount} reject`}
          mono
        />
        <ProofRow
          label="Dimensions"
          value={`${VERIFIED_PROOF.width}×${VERIFIED_PROOF.height} · ${VERIFIED_PROOF.bytes.toLocaleString()} B`}
          mono
        />
        <ProofRow
          label="SHA-256"
          value={shortSha(VERIFIED_PROOF.sha256)}
          mono
        />
      </dl>

      <p className="mt-6 max-w-2xl text-sm leading-relaxed text-fg-muted">
        From a complete origin run stored in B2. Open the studio to request a
        fresh key and watch MISS-GENERATED, then HIT, on live response headers.
      </p>
    </section>
  )
}
