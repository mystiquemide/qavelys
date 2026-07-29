import { createContext, useContext } from 'react'

export type RouterValue = {
  path: string
  navigate: (to: string, options?: { replace?: boolean }) => void
}

export const RouterContext = createContext<RouterValue | null>(null)

function useRouter(): RouterValue {
  const router = useContext(RouterContext)
  if (!router) throw new Error('Router components must be inside Router')
  return router
}

export function usePathname(): string {
  return useRouter().path.split('?')[0]
}

export function useNavigate(): RouterValue['navigate'] {
  return useRouter().navigate
}
