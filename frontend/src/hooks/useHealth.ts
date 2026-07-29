import { useCallback, useEffect, useState } from 'react'
import { fetchHealth } from '../api/client'
import type { HealthState } from '../api/types'

const POLL_MS = 30_000

export function useHealth(poll = true): HealthState & { refresh: () => void } {
  const [state, setState] = useState<HealthState>({ status: 'checking' })
  const [tick, setTick] = useState(0)

  const refresh = useCallback(() => {
    setTick((n) => n + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    let cancelled = false

    setState((prev) =>
      prev.status === 'online' ? prev : { status: 'checking' },
    )

    fetchHealth(controller.signal)
      .then((data) => {
        if (!cancelled) {
          setState({ status: 'online', data })
        }
      })
      .catch((err: unknown) => {
        if (cancelled || controller.signal.aborted) return
        const message =
          err instanceof Error ? err.message : 'Backend did not respond'
        setState({ status: 'unavailable', error: message })
      })

    return () => {
      cancelled = true
      controller.abort()
    }
  }, [tick])

  useEffect(() => {
    if (!poll) return
    const id = window.setInterval(() => {
      setTick((n) => n + 1)
    }, POLL_MS)
    return () => window.clearInterval(id)
  }, [poll])

  return { ...state, refresh }
}
