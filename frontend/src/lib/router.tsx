import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type AnchorHTMLAttributes,
  type MouseEvent,
  type ReactNode,
} from 'react'
import { RouterContext, useNavigate, usePathname } from './router-state'

export function Router({ children }: { children: ReactNode }) {
  const [path, setPath] = useState(
    () => window.location.pathname + window.location.search,
  )

  useEffect(() => {
    const onPopState = () =>
      setPath(window.location.pathname + window.location.search)
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  const navigate = useCallback(
    (to: string, options?: { replace?: boolean }) => {
      if (options?.replace) {
        window.history.replaceState(null, '', to)
      } else {
        window.history.pushState(null, '', to)
      }
      setPath(window.location.pathname + window.location.search)
      window.scrollTo({ top: 0, behavior: 'auto' })
    },
    [],
  )

  const value = useMemo(() => ({ path, navigate }), [navigate, path])
  return (
    <RouterContext.Provider value={value}>{children}</RouterContext.Provider>
  )
}

type LinkProps = Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href'> & {
  to: string
}

export function Link({ to, onClick, ...props }: LinkProps) {
  const navigate = useNavigate()

  const handleClick = (event: MouseEvent<HTMLAnchorElement>) => {
    onClick?.(event)
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey ||
      props.target
    ) {
      return
    }
    event.preventDefault()
    navigate(to)
  }

  return <a {...props} href={to} onClick={handleClick} />
}

type NavLinkProps = Omit<LinkProps, 'className'> & {
  className?: string | ((state: { isActive: boolean }) => string)
  end?: boolean
}

export function NavLink({
  to,
  className,
  end = false,
  ...props
}: NavLinkProps) {
  const path = usePathname()
  const isActive = end ? path === to : path === to || path.startsWith(`${to}/`)
  const resolvedClass =
    typeof className === 'function' ? className({ isActive }) : className
  return <Link {...props} to={to} className={resolvedClass} />
}
