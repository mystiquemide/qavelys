import type { Page } from '@playwright/test'

const SEED_KEY = 'demo/curl-e2e-fixed-20260729112509.png'
const SEED_RUN = '3a6e355e-84ee-4049-9a51-96962a5b11b7'
const GENERATED_RUN = '11111111-2222-4333-8444-555555555555'
const FAILED_RUN = '2f91024f-7c1b-4e92-b210-bab399e1d2da'
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2nGQAAAAASUVORK5CYII=',
  'base64',
)

type Options = {
  generationFails?: boolean
  generationAuthRequired?: boolean
}

type MockState = {
  generationRequests: number
  generatedKeys: Set<string>
}

function receipt(runId: string, assetKey: string, status = 'completed') {
  if (status === 'failed') {
    return {
      run_id: runId,
      asset_key: assetKey,
      status: 'failed',
      failed_at: '2026-07-29T11:00:00Z',
      error_type: 'provider_failure',
      error_message: 'Provider request failed safely.',
      b2: { receipt_key: `receipts/errors/${runId}.json` },
      hashes: { receipt_sha256: 'f'.repeat(64) },
    }
  }
  return {
    run_id: runId,
    asset_key: assetKey,
    status: 'completed',
    completed_at: '2026-07-29T11:25:09Z',
    genblaze: {
      provider: 'nvidia-image',
      model: 'black-forest-labs/flux.2-klein-4b',
      manifest_key: `genblaze/runs/origin/${runId}/manifest.json`,
    },
    b2: {
      final_key: `final/${assetKey}`,
      receipt_key: `receipts/${runId}.json`,
      rejects: [{ key: `rejects/${runId}/candidate_1.png` }],
    },
    hashes: {
      asset_sha256: 'e50c57262c5a365df90a21bd1288f6171b6bc595a13eb7fb20c5d4bea045f444',
      receipt_sha256: 'a'.repeat(64),
    },
    quality_gate: {
      winner_candidate_id: 'candidate_2',
      rejected: [{ candidate_id: 'candidate_1', reasons: ['larger file'] }],
    },
  }
}

export async function installMockBackend(
  page: Page,
  options: Options = {},
): Promise<MockState> {
  const state: MockState = {
    generationRequests: 0,
    generatedKeys: new Set(),
  }

  await page.route('**/*', async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname

    if (path === '/health') {
      await route.fulfill({
        json: {
          status: 'ok',
          service: 'qavelys',
          b2: {
            configured: true,
            endpoint: 'https://s3.example.test',
            region: 'test',
            bucket: 'qavelys-test',
            key_id_present: true,
            application_key_present: true,
          },
          genblaze: {
            configured: true,
            provider_mode: 'mock',
            default_image_provider: 'nvidia',
            nvidia_api_key_present: true,
          },
          groq: {
            configured: true,
            model: 'mock',
            api_key_present: true,
            prompt_refinement_enabled: true,
            prompt_refinement_configured: true,
          },
          origin: {
            public_base_url: null,
            allowed_prefixes: ['product/', 'demo/', 'social/'],
            rules_path: 'rules.json',
            max_generations_per_minute: 10,
            max_generations_per_client_per_hour: 3,
            max_generations_per_day: 25,
            generation_auth_required:
              options.generationAuthRequired ?? false,
            generation_auth_configured:
              options.generationAuthRequired ?? false,
            trusted_client_ip_header_configured: true,
          },
          quality_gate: {
            model_check_enabled: false,
            min_width: 1024,
            min_height: 576,
            max_bytes: 5_000_000,
          },
        },
      })
      return
    }

    if (path.startsWith('/api/assets/')) {
      const key = decodeURIComponent(path.slice('/api/assets/'.length))
      if (key !== SEED_KEY && !state.generatedKeys.has(key)) {
        await route.fulfill({ status: 404, json: { detail: 'Not stored' } })
        return
      }
      await route.fulfill({
        status: 200,
        contentType: 'image/png',
        body: PNG,
        headers: {
          'X-Origin-Cache': 'HIT',
          'X-Origin-Run-Id': key === SEED_KEY ? SEED_RUN : GENERATED_RUN,
          'X-Origin-Asset-SHA256': 'e'.repeat(64),
          'X-Origin-Provider': 'nvidia-image',
          'X-Origin-Model': 'black-forest-labs/flux.2-klein-4b',
          'X-Origin-Quality-Winner': 'candidate_2',
          'X-Origin-Reject-Count': '1',
          'X-Origin-Read-Only': 'true',
        },
      })
      return
    }

    if (path.startsWith('/assets/')) {
      const key = decodeURIComponent(path.slice('/assets/'.length))
      if (options.generationAuthRequired) {
        const authorization = route.request().headers().authorization
        if (!authorization) {
          await route.fulfill({
            status: 401,
            json: { detail: 'Generation access code required' },
          })
          return
        }
        if (authorization !== 'Bearer demo-access') {
          await route.fulfill({
            status: 403,
            json: { detail: 'Generation access code was not accepted' },
          })
          return
        }
      }
      state.generationRequests += 1
      if (options.generationFails) {
        await route.fulfill({
          status: 502,
          json: { detail: 'Media generation failed' },
          headers: {
            'X-Origin-Run-Id': FAILED_RUN,
            'X-Origin-Receipt': `/api/runs/${FAILED_RUN}`,
          },
        })
        return
      }
      state.generatedKeys.add(key)
      await route.fulfill({
        status: 200,
        contentType: 'image/png',
        body: PNG,
        headers: {
          'X-Origin-Cache': 'MISS-GENERATED',
          'X-Origin-Run-Id': GENERATED_RUN,
          'X-Origin-Asset-SHA256': 'e'.repeat(64),
          'X-Origin-Provider': 'nvidia-image',
          'X-Origin-Model': 'black-forest-labs/flux.2-klein-4b',
          'X-Origin-Quality-Winner': 'candidate_2',
          'X-Origin-Reject-Count': '1',
        },
      })
      return
    }

    if (path === '/api/runs') {
      await route.fulfill({
        json: {
          count: 2,
          runs: [
            {
              run_id: SEED_RUN,
              asset_key: SEED_KEY,
              status: 'completed',
              timestamp: '2026-07-29T11:25:09Z',
              provider: 'nvidia-image',
              model: 'black-forest-labs/flux.2-klein-4b',
              receipt_key: `receipts/${SEED_RUN}.json`,
              receipt_sha256: 'a'.repeat(64),
            },
            {
              run_id: FAILED_RUN,
              asset_key: 'demo/failed.png',
              status: 'failed',
              timestamp: '2026-07-29T11:00:00Z',
              provider: 'nvidia-image',
              model: 'black-forest-labs/flux.2-klein-4b',
              error_type: 'provider_failure',
              receipt_key: `receipts/errors/${FAILED_RUN}.json`,
              receipt_sha256: 'f'.repeat(64),
            },
          ],
        },
      })
      return
    }

    if (path.startsWith('/api/runs/')) {
      const runId = path.slice('/api/runs/'.length)
      const payload =
        runId === FAILED_RUN
          ? receipt(FAILED_RUN, 'demo/failed.png', 'failed')
          : receipt(
              runId,
              runId === SEED_RUN
                ? SEED_KEY
                : [...state.generatedKeys][0] ?? 'demo/generated.png',
            )
      await route.fulfill({ json: payload })
      return
    }

    if (path.startsWith('/api/verify/')) {
      const runId = path.slice('/api/verify/'.length)
      await route.fulfill({
        json: {
          run_id: runId,
          verified: true,
          checks:
            runId === FAILED_RUN
              ? { receipt_hash: true, receipt_json: true, failure_status: true }
              : {
                  receipt_hash: true,
                  receipt_json: true,
                  run_id: true,
                  final_present: true,
                  final_hash: true,
                  final_receipt_link: true,
                  manifest: true,
                  rejects: true,
                  sources: true,
                },
        },
      })
      return
    }

    await route.continue()
  })

  return state
}
