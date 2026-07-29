import type { ReactNode } from 'react'
import { Link } from '../lib/router'

type Props = {
  children: ReactNode
  className?: string
  to?: string
  href?: string
}

/**
 * Good Fella-style underline wipe on text links.
 */
export function TextLink({ children, className, to, href }: Props) {
  const classes = [
    'group relative inline-flex min-h-11 w-fit cursor-pointer items-center text-sm font-medium text-fg outline-none',
    'focus-visible:ring-2 focus-visible:ring-brand/50 focus-visible:ring-offset-2 focus-visible:ring-offset-bg',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  const underline = (
    <span
      className="pointer-events-none absolute inset-x-0 -bottom-1"
      aria-hidden
    >
      <span className="absolute inset-x-0 top-0 h-px origin-left scale-x-100 bg-current transition-transform duration-700 ease-[var(--ease-link-wipe)] delay-300 group-hover:origin-right group-hover:scale-x-0 group-hover:delay-0 group-focus-visible:origin-right group-focus-visible:scale-x-0 group-focus-visible:delay-0" />
      <span className="absolute inset-x-0 top-0 h-px origin-right scale-x-0 bg-current transition-transform duration-700 ease-[var(--ease-link-wipe)] delay-0 group-hover:origin-left group-hover:scale-x-100 group-hover:delay-300 group-focus-visible:origin-left group-focus-visible:scale-x-100 group-focus-visible:delay-300" />
    </span>
  )

  if (to) {
    return (
      <Link to={to} className={classes}>
        {children}
        {underline}
      </Link>
    )
  }

  return (
    <a href={href} className={classes}>
      {children}
      {underline}
    </a>
  )
}
