import { lazy, Suspense } from 'react'
import { useHealth } from './hooks/useHealth'
import { Router } from './lib/router'
import { usePathname } from './lib/router-state'
import { Landing } from './pages/Landing'
import { Receipt } from './pages/Receipt'
import { Studio } from './pages/Studio'

const Docs = lazy(() =>
  import('./pages/Docs').then((module) => ({ default: module.Docs })),
)

export default function App() {
  return (
    <Router>
      <AppRoutes />
    </Router>
  )
}

function AppRoutes() {
  const health = useHealth(true)
  const { refresh, ...healthState } = health
  const path = usePathname()
  const runMatch = /^\/runs\/([^/]+)$/.exec(path)

  if (path === '/docs' || path.startsWith('/docs/')) {
    return (
      <Suspense
        fallback={
          <div className="min-h-screen bg-bg px-4 py-12 text-fg sm:px-6 lg:px-10">
            <p role="status" className="text-sm text-fg-muted">
              Loading documentation
            </p>
          </div>
        }
      >
        <Docs health={healthState} onRetryHealth={refresh} />
      </Suspense>
    )
  }
  if (path === '/studio') {
    return <Studio health={healthState} onRetryHealth={refresh} />
  }
  if (runMatch) {
    return (
      <Receipt
        runId={decodeURIComponent(runMatch[1])}
        health={healthState}
        onRetryHealth={refresh}
      />
    )
  }
  return <Landing health={healthState} onRetryHealth={refresh} />
}
