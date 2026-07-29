type Props = {
  className?: string
  title?: string
  /** When true, hide from AT (use next to visible "Qavelys" text). */
  decorative?: boolean
}

/**
 * Qavelys mark: media frame + origin Q.
 * Inline SVG so it stays crisp in the nav at any density.
 */
export function BrandMark({
  className,
  title = 'Qavelys',
  decorative = false,
}: Props) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 64 64"
      fill="none"
      className={className}
      role={decorative ? 'presentation' : 'img'}
      aria-hidden={decorative ? true : undefined}
      aria-label={decorative ? undefined : title}
    >
      {!decorative && <title>{title}</title>}
      <rect
        x="8"
        y="8"
        width="48"
        height="48"
        rx="11"
        stroke="currentColor"
        strokeWidth="5.5"
      />
      <circle
        cx="38"
        cy="36"
        r="12"
        stroke="currentColor"
        strokeWidth="5.5"
      />
      <path
        d="M46.5 44.5 L53 51"
        stroke="currentColor"
        strokeWidth="5.5"
        strokeLinecap="round"
      />
    </svg>
  )
}
