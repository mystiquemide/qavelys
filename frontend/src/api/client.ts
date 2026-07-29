import type {
  HealthPayload,
  OriginHeaders,
  RunListResponse,
  RunReceipt,
  VerifyResult,
} from './types'
import { OriginRequestError } from './types'
import { assetUrl, storedAssetUrl } from '../config/proof'

/**
 * Relative-path API client. In dev, Vite proxies these to the backend.
 * Never hardcode localhost for production requests.
 */
async function getJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...init?.headers,
    },
  })

  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new Error(
      detail
        ? `Request failed (${response.status}): ${detail.slice(0, 200)}`
        : `Request failed (${response.status})`,
    )
  }

  return (await response.json()) as T
}

function readOriginHeaders(response: Response): OriginHeaders {
  return {
    cache: response.headers.get('X-Origin-Cache'),
    runId: response.headers.get('X-Origin-Run-Id'),
    sha256: response.headers.get('X-Origin-Asset-SHA256'),
    provider: response.headers.get('X-Origin-Provider'),
    model: response.headers.get('X-Origin-Model'),
    manifestKey: response.headers.get('X-Origin-Manifest-Key'),
    winner: response.headers.get('X-Origin-Quality-Winner'),
    rejectCount: response.headers.get('X-Origin-Reject-Count'),
    receiptPath: response.headers.get('X-Origin-Receipt'),
    retryAfter: response.headers.get('Retry-After'),
  }
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthPayload> {
  return getJson<HealthPayload>('/health', { signal })
}

export async function fetchRun(
  runId: string,
  signal?: AbortSignal,
): Promise<RunReceipt> {
  return getJson<RunReceipt>(`/api/runs/${encodeURIComponent(runId)}`, {
    signal,
  })
}

export async function fetchRuns(
  limit = 20,
  signal?: AbortSignal,
): Promise<RunListResponse> {
  return getJson<RunListResponse>(`/api/runs?limit=${limit}`, { signal })
}

export async function fetchVerify(
  runId: string,
  signal?: AbortSignal,
): Promise<VerifyResult> {
  return getJson<VerifyResult>(`/api/verify/${encodeURIComponent(runId)}`, {
    signal,
  })
}

export async function fetchAsset(
  key: string,
  signal?: AbortSignal,
  generationToken?: string,
): Promise<{ blob: Blob; headers: OriginHeaders; contentType: string }> {
  return fetchAssetResponse(
    assetUrl(key),
    signal,
    true,
    generationToken,
  )
}

export async function fetchStoredAsset(
  key: string,
  signal?: AbortSignal,
): Promise<{ blob: Blob; headers: OriginHeaders; contentType: string }> {
  return fetchAssetResponse(storedAssetUrl(key), signal, false)
}

async function fetchAssetResponse(
  path: string,
  signal: AbortSignal | undefined,
  generatesOnMiss: boolean,
  generationToken?: string,
): Promise<{ blob: Blob; headers: OriginHeaders; contentType: string }> {
  const response = await fetch(path, {
    signal,
    headers: {
      Accept: 'image/*,*/*',
      ...(generationToken
        ? { Authorization: `Bearer ${generationToken}` }
        : {}),
    },
  })
  const headers = readOriginHeaders(response)
  if (!response.ok) {
    const bodyText = await response.text().catch(() => '')
    let message = `Asset request failed (${response.status})`
    if (response.status === 429) {
      message = headers.retryAfter
        ? `Rate limited. Retry after ${headers.retryAfter}s.`
        : 'Rate limited. Try again shortly.'
    } else if (response.status === 401) {
      message = 'Generation access code required.'
    } else if (response.status === 403) {
      message = 'Generation access code was not accepted.'
    } else if (response.status === 503 && generatesOnMiss) {
      message = 'Generation access is not configured on the server.'
    } else if (response.status === 404) {
      message = generatesOnMiss
        ? 'No generation rule matches this key.'
        : 'This asset is not currently stored in B2.'
    } else if (response.status === 400) {
      message = 'Invalid asset key.'
    } else if (response.status === 502) {
      message = headers.runId
        ? 'Generation or storage failed. A receipt may still exist.'
        : 'Generation or storage failed.'
    }
    throw new OriginRequestError(message, response.status, headers, bodyText)
  }
  const blob = await response.blob()
  return {
    blob,
    headers,
    contentType: response.headers.get('Content-Type') ?? blob.type,
  }
}
