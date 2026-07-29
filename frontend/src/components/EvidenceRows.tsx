type Row = {
  label: string
  value: string
  mono?: boolean
}

export function EvidenceRows({ rows }: { rows: Row[] }) {
  return (
    <dl className="border-t border-border">
      {rows.map((row) => (
        <div
          key={row.label}
          className="grid grid-cols-1 gap-1 border-b border-border py-2.5 sm:grid-cols-[140px_1fr] sm:items-baseline sm:gap-4"
        >
          <dt className="text-xs font-medium uppercase tracking-wider text-fg-muted">
            {row.label}
          </dt>
          <dd
            className={[
              'min-w-0 text-sm break-all text-fg',
              row.mono ? 'font-mono text-[12px]' : '',
            ].join(' ')}
          >
            {row.value || 'n/a'}
          </dd>
        </div>
      ))}
    </dl>
  )
}
