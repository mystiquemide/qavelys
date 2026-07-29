import { useEffect, useState } from 'react'
import { fetchStoredAsset } from '../api/client'
import { VERIFIED_PROOF } from '../config/proof'

type ProofAssetState =
  | { status: 'idle' | 'loading' }
  | { status: 'ready'; objectUrl: string; cache: string | null }
  | { status: 'missing'; error: string }

/**
 * Loads the verified seed asset from the origin (real B2 path via /assets).
 * Never invents image bytes. Fails cleanly if backend is down.
 */
export function useProofAsset(enabled: boolean): ProofAssetState {
  const [state, setState] = useState<ProofAssetState>({
    status: enabled ? 'loading' : 'idle',
  })

  useEffect(() => {
    if (!enabled) {
      setState({ status: 'idle' })
      return
    }

    const controller = new AbortController()
    let objectUrl: string | null = null
    let cancelled = false

    setState({ status: 'loading' })

    fetchStoredAsset(VERIFIED_PROOF.assetKey, controller.signal)
      .then(({ blob, headers }) => {
        if (cancelled) return
        objectUrl = URL.createObjectURL(blob)
        setState({
          status: 'ready',
          objectUrl,
          cache: headers.cache,
        })
      })
      .catch((err: unknown) => {
        if (cancelled || controller.signal.aborted) return
        const message =
          err instanceof Error ? err.message : 'Could not load proof asset'
        setState({ status: 'missing', error: message })
      })

    return () => {
      cancelled = true
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [enabled])

  return state
}
