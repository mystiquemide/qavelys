import type { ReactNode } from 'react'
import { Link } from '../lib/router'

type Common = {
  children: ReactNode
  className?: string
  'data-testid'?: string
}

type LinkProps = Common & {
  to: string
  href?: never
  onClick?: never
  type?: never
  disabled?: never
}

type AnchorProps = Common & {
  href: string
  to?: never
  onClick?: never
  type?: never
  disabled?: never
}

type ButtonProps = Common & {
  onClick?: () => void
  type?: 'button' | 'submit'
  disabled?: boolean
  to?: never
  href?: never
}

type Props = LinkProps | AnchorProps | ButtonProps

// Good Fella CTAs: solid fill, no heavy radius (open product chrome)
const baseClass =
  'group inline-flex min-h-11 items-center justify-center gap-2 bg-brand px-5 py-3 text-sm font-semibold text-white transition-colors duration-200 hover:bg-brand-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/50 focus-visible:ring-offset-2 focus-visible:ring-offset-bg disabled:cursor-not-allowed disabled:opacity-50'

function Arrow() {
  return (
    <span
      className="inline-block transition-transform duration-300 ease-[var(--ease-power2-out)] group-hover:translate-x-0.5"
      aria-hidden
    >
      →
    </span>
  )
}

export function PrimaryButton(props: Props) {
  const className = [baseClass, props.className].filter(Boolean).join(' ')

  const testId = props['data-testid']

  if ('to' in props && props.to) {
    return (
      <Link to={props.to} className={className} data-testid={testId}>
        <span>{props.children}</span>
        <Arrow />
      </Link>
    )
  }

  if ('href' in props && props.href) {
    return (
      <a href={props.href} className={className} data-testid={testId}>
        <span>{props.children}</span>
        <Arrow />
      </a>
    )
  }

  return (
    <button
      type={props.type ?? 'button'}
      onClick={props.onClick}
      disabled={props.disabled}
      className={className}
      data-testid={testId}
    >
      <span>{props.children}</span>
      <Arrow />
    </button>
  )
}
