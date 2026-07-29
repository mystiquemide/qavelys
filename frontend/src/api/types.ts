export type HealthPayload = {
  status: string
  service: string
  b2: {
    configured: boolean
    endpoint: string | null
    region: string | null
    bucket: string | null
    key_id_present: boolean
    application_key_present: boolean
  }
  genblaze: {
    configured: boolean
    provider_mode: string | null
    default_image_provider: string | null
    nvidia_api_key_present: boolean
  }
  groq: {
    configured: boolean
    model: string | null
    api_key_present: boolean
    prompt_refinement_enabled: boolean
    prompt_refinement_configured: boolean
  }
  origin: {
    public_base_url: string | null
    allowed_prefixes: string[]
    rules_path: string | null
    max_generations_per_minute: number | null
    max_generations_per_client_per_hour: number | null
    max_generations_per_day: number | null
    generation_auth_required: boolean
    generation_auth_configured: boolean
    trusted_client_ip_header_configured: boolean
  }
  quality_gate: {
    model_check_enabled: boolean
    min_width: number | null
    min_height: number | null
    max_bytes: number | null
  }
}

export type HealthState =
  | { status: 'checking' }
  | { status: 'online'; data: HealthPayload }
  | { status: 'unavailable'; error: string }

export type OriginHeaders = {
  cache: string | null
  runId: string | null
  sha256: string | null
  provider: string | null
  model: string | null
  manifestKey: string | null
  winner: string | null
  rejectCount: string | null
  receiptPath: string | null
  retryAfter: string | null
}

export type RunListItem = {
  run_id: string
  asset_key: string
  status: string
  timestamp: string
  provider: string
  model: string
  error_type?: string
  receipt_key: string
  receipt_sha256: string
}

export type RunListResponse = {
  runs: RunListItem[]
  count: number
}

export type RunReceipt = {
  run_id: string
  asset_key?: string
  status: string
  completed_at?: string
  failed_at?: string
  error_type?: string
  error_message?: string
  rule?: { id?: string; prompt?: string; sha256?: string }
  genblaze?: {
    provider?: string
    model?: string
    manifest_key?: string
    manifest_sha256?: string
  }
  b2?: {
    final_key?: string
    receipt_key?: string
    rejects?: Array<{ key?: string; sha256?: string }>
    sources?: Array<{ key?: string; sha256?: string }>
  }
  hashes?: { asset_sha256?: string; receipt_sha256?: string }
  quality_gate?: {
    winner_candidate_id?: string
    winner?: {
      candidate_id?: string
      width?: number
      height?: number
      bytes?: number
      format?: string
    }
    rejected?: Array<{
      candidate_id?: string
      reasons?: string[]
      width?: number
      height?: number
      bytes?: number
    }>
  }
  [key: string]: unknown
}

export type VerifyResult = {
  run_id: string
  verified: boolean
  checks: Record<string, boolean>
  receipt_key?: string
  receipt_sha256?: string
  final_key?: string
}

export class OriginRequestError extends Error {
  status: number
  headers: OriginHeaders
  bodyText: string

  constructor(
    message: string,
    status: number,
    headers: OriginHeaders,
    bodyText: string,
  ) {
    super(message)
    this.name = 'OriginRequestError'
    this.status = status
    this.headers = headers
    this.bodyText = bodyText
  }
}
