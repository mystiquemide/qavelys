import { Container, getContainer } from '@cloudflare/containers'

type QavelysEnv = {
  ASSETS: Fetcher
  QAVELYS_CONTAINER: DurableObjectNamespace<QavelysContainer>
  BACKBLAZE_B2_ENDPOINT: string
  BACKBLAZE_B2_REGION: string
  BACKBLAZE_B2_BUCKET: string
  BACKBLAZE_B2_KEY_ID: string
  BACKBLAZE_B2_APPLICATION_KEY: string
  ORIGIN_ALLOWED_PREFIXES: string
  ORIGIN_RULES_PATH: string
  ORIGIN_MAX_GENERATIONS_PER_MINUTE: string
  ORIGIN_MAX_GENERATIONS_PER_CLIENT_PER_HOUR: string
  ORIGIN_MAX_GENERATIONS_PER_DAY: string
  ORIGIN_REQUIRE_GENERATION_AUTH: string
  ORIGIN_TRUSTED_CLIENT_IP_HEADER: string
  ORIGIN_GENERATION_TOKEN: string
  GENBLAZE_PROVIDER_MODE: string
  GENBLAZE_DEFAULT_IMAGE_PROVIDER: string
  GENBLAZE_IMAGE_MODEL: string
  GENBLAZE_TIMEOUT_SECONDS: string
  NVIDIA_API_KEY: string
  GROQ_API_KEY: string
  GROQ_MODEL: string
  GROQ_PROMPT_REFINEMENT_ENABLED: string
  GROQ_TIMEOUT_SECONDS: string
  QUALITY_GATE_ENABLE_MODEL_CHECK: string
  QUALITY_GATE_MIN_WIDTH: string
  QUALITY_GATE_MIN_HEIGHT: string
  QUALITY_GATE_MAX_BYTES: string
}

const API_PREFIXES = [
  '/health',
  '/assets/',
  '/api/',
  '/judge/',
  '/reports/',
  '/openapi.json',
]

const CONTAINER_ENV_KEYS = [
  'BACKBLAZE_B2_ENDPOINT',
  'BACKBLAZE_B2_REGION',
  'BACKBLAZE_B2_BUCKET',
  'BACKBLAZE_B2_KEY_ID',
  'BACKBLAZE_B2_APPLICATION_KEY',
  'ORIGIN_ALLOWED_PREFIXES',
  'ORIGIN_RULES_PATH',
  'ORIGIN_MAX_GENERATIONS_PER_MINUTE',
  'ORIGIN_MAX_GENERATIONS_PER_CLIENT_PER_HOUR',
  'ORIGIN_MAX_GENERATIONS_PER_DAY',
  'ORIGIN_REQUIRE_GENERATION_AUTH',
  'ORIGIN_TRUSTED_CLIENT_IP_HEADER',
  'ORIGIN_GENERATION_TOKEN',
  'GENBLAZE_PROVIDER_MODE',
  'GENBLAZE_DEFAULT_IMAGE_PROVIDER',
  'GENBLAZE_IMAGE_MODEL',
  'GENBLAZE_TIMEOUT_SECONDS',
  'NVIDIA_API_KEY',
  'GROQ_API_KEY',
  'GROQ_MODEL',
  'GROQ_PROMPT_REFINEMENT_ENABLED',
  'GROQ_TIMEOUT_SECONDS',
  'QUALITY_GATE_ENABLE_MODEL_CHECK',
  'QUALITY_GATE_MIN_WIDTH',
  'QUALITY_GATE_MIN_HEIGHT',
  'QUALITY_GATE_MAX_BYTES',
] as const

const SECURITY_HEADERS = {
  'Content-Security-Policy':
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  'Referrer-Policy': 'no-referrer',
  'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
} as const

export class QavelysContainer extends Container {
  defaultPort = 8000
  requiredPorts = [8000]
  sleepAfter = '10m'
  enableInternet = true
  pingEndpoint = '/health'
}

export function isContainerRoute(pathname: string): boolean {
  return API_PREFIXES.some(
    (prefix) =>
      pathname === prefix.replace(/\/$/, '') ||
      (prefix.endsWith('/') && pathname.startsWith(prefix)),
  )
}

function containerEnvironment(
  env: QavelysEnv,
  publicOrigin: string,
): Record<string, string> {
  const result: Record<string, string> = {
    ORIGIN_PUBLIC_BASE_URL: publicOrigin,
  }
  for (const key of CONTAINER_ENV_KEYS) {
    const value = env[key]
    if (!value) throw new Error(`Required runtime binding is missing: ${key}`)
    result[key] = value
  }
  return result
}

async function sameSecret(left: string, right: string): Promise<boolean> {
  const encoder = new TextEncoder()
  const [leftHash, rightHash] = await Promise.all([
    crypto.subtle.digest('SHA-256', encoder.encode(left)),
    crypto.subtle.digest('SHA-256', encoder.encode(right)),
  ])
  const leftBytes = new Uint8Array(leftHash)
  const rightBytes = new Uint8Array(rightHash)
  let difference = 0
  for (let index = 0; index < leftBytes.length; index += 1) {
    difference |= leftBytes[index] ^ rightBytes[index]
  }
  return difference === 0
}

async function generationAuthFailure(
  request: Request,
  env: QavelysEnv,
): Promise<Response | null> {
  const pathname = new URL(request.url).pathname
  if (!pathname.startsWith('/assets/')) return null
  if (!env.ORIGIN_GENERATION_TOKEN) {
    return jsonError(503, 'Generation authentication is not configured')
  }
  const authorization = request.headers.get('Authorization') ?? ''
  const [scheme, supplied = ''] = authorization.split(' ', 2)
  if (scheme.toLowerCase() !== 'bearer' || !supplied) {
    const response = jsonError(401, 'Generation access code required')
    response.headers.set('WWW-Authenticate', 'Bearer')
    return response
  }
  if (!(await sameSecret(supplied, env.ORIGIN_GENERATION_TOKEN))) {
    return jsonError(403, 'Generation access code was not accepted')
  }
  return null
}

function jsonError(status: number, detail: string): Response {
  return new Response(JSON.stringify({ detail }), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function secure(response: Response): Response {
  const secured = new Response(response.body, response)
  for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
    secured.headers.set(name, value)
  }
  return secured
}

async function serveAsset(request: Request, env: QavelysEnv): Promise<Response> {
  const response = await env.ASSETS.fetch(request)
  const contentType = response.headers.get('Content-Type') ?? ''
  if (!contentType.includes('text/html')) return secure(response)

  const origin = new URL(request.url).origin
  const html = (await response.text()).replaceAll('__QAVELYS_ORIGIN__', origin)
  return secure(
    new Response(html, {
      status: response.status,
      headers: response.headers,
    }),
  )
}

export default {
  async fetch(request: Request, env: QavelysEnv): Promise<Response> {
    const url = new URL(request.url)
    if (!isContainerRoute(url.pathname)) {
      return serveAsset(request, env)
    }

    const authFailure = await generationAuthFailure(request, env)
    if (authFailure) return secure(authFailure)

    try {
      const container = getContainer(env.QAVELYS_CONTAINER, 'primary')
      await container.startAndWaitForPorts({
        ports: [8000],
        startOptions: {
          envVars: containerEnvironment(env, url.origin),
        },
        cancellationOptions: {
          portReadyTimeoutMS: 120_000,
        },
      })

      const headers = new Headers(request.headers)
      headers.delete('X-Qavelys-Client-IP')
      headers.set(
        'X-Qavelys-Client-IP',
        request.headers.get('CF-Connecting-IP') ?? 'unknown',
      )
      return secure(await container.fetch(new Request(request, { headers })))
    } catch (error) {
      console.error('qavelys_container_unavailable', {
        errorType: error instanceof Error ? error.name : 'unknown',
      })
      const response = jsonError(503, 'Qavelys is starting. Try again shortly.')
      response.headers.set('Retry-After', '5')
      return secure(response)
    }
  },
} satisfies ExportedHandler<QavelysEnv>
