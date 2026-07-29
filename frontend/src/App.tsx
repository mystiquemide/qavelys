import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { useHealth } from './hooks/useHealth'
import { Landing } from './pages/Landing'
import { Receipt } from './pages/Receipt'
import { Studio } from './pages/Studio'

export default function App() {
  const health = useHealth(true)
  const { refresh, ...healthState } = health

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            <Landing health={healthState} onRetryHealth={refresh} />
          }
        />
        <Route
          path="/studio"
          element={
            <Studio health={healthState} onRetryHealth={refresh} />
          }
        />
        <Route
          path="/runs/:runId"
          element={
            <Receipt health={healthState} onRetryHealth={refresh} />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
