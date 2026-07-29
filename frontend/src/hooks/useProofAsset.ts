import { useEffect, useState } from 'react'
import { assetUrl, VERIFIED_PROOF } from '../config/proof'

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

    fetch(assetUrl(VERIFIED_PROOF.assetKey), {
      signal: controller.signal,
      headers: { Accept: 'image/*' },
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Asset request failed (${response.status})`)
        }
        const blob = await response.blob()
        if (cancelled) return
        objectUrl = URL.createObjectURL(blob)
        setState({
          status: 'ready',
          objectUrl,
          cache: response.headers.get('X-Origin-Cache'),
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
