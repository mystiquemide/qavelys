type Props = {
  label: string
  tone?: 'neutral' | 'brand' | 'ok' | 'danger'
}

const tones: Record<NonNullable<Props['tone']>, string> = {
  neutral: 'border-border text-fg-muted',
  brand: 'border-brand/30 bg-brand/10 text-brand',
  ok: 'border-ok/30 bg-ok/10 text-ok',
  danger: 'border-danger/30 bg-danger/10 text-danger',
}

export function StatusChip({ label, tone = 'neutral' }: Props) {
  return (
    <span
      data-testid={`chip-${label.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`}
      className={[
        'inline-flex items-center border px-2 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wide',
        tones[tone],
      ].join(' ')}
    >
      {label}
    </span>
  )
}
