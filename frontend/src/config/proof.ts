/**
 * Verified seed run from the backend handoff.
 * Used for first-paint proof without inventing metrics.
 * Values match docs/FRONTEND_HANDOFF.md (complete proof run).
 */
export const VERIFIED_PROOF = {
  assetKey: 'demo/curl-e2e-fixed-20260729112509.png',
  runId: '3a6e355e-84ee-4049-9a51-96962a5b11b7',
  firstRequest: 'MISS-GENERATED',
  secondRequest: 'HIT',
  width: 1328,
  height: 800,
  bytes: 423818,
  sha256: 'e50c57262c5a365df90a21bd1288f6171b6bc595a13eb7fb20c5d4bea045f444',
  provider: 'nvidia-image',
  model: 'black-forest-labs/flux.2-klein-4b',
  winner: 'candidate_2',
  rejectCount: 1,
} as const

export function assetUrl(key: string): string {
  return `/assets/${key}`
}

export function storedAssetUrl(key: string): string {
  return `/api/assets/${key}`
}

export function shortSha(sha: string, head = 12, tail = 8): string {
  if (sha.length <= head + tail + 1) return sha
  return `${sha.slice(0, head)}…${sha.slice(-tail)}`
}
