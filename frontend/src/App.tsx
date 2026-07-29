import { useHealth } from './hooks/useHealth'
import { Router } from './lib/router'
import { usePathname } from './lib/router-state'
import { Landing } from './pages/Landing'
import { Receipt } from './pages/Receipt'
import { Studio } from './pages/Studio'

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
