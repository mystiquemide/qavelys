import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { installMockBackend } from './mock-backend'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const shotsDir = path.join(__dirname, '..', '..', 'docs', 'screenshots')
const liveProof = process.env.LIVE_PROOF === '1'

async function setupBackend(page: Parameters<typeof installMockBackend>[0]) {
  if (!liveProof) await installMockBackend(page)
}

test.describe('Qavelys smoke', () => {
  test('landing shows product story and CTA', async ({ page }, testInfo) => {
    await setupBackend(page)
    await page.goto('/', { waitUntil: 'networkidle' })
    await expect(page.getByTestId('landing-page')).toBeVisible()
    await expect(page.getByTestId('landing-headline')).toContainText(
      'Generate once. Serve from B2.',
    )
    await expect(page.getByTestId('hero-open-studio')).toBeVisible()

    // No horizontal overflow (after page is stable)
    await page.waitForTimeout(200)
    const { scrollWidth, clientWidth } = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
    }))
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 1)

    if (liveProof) {
      await page.screenshot({
        path: path.join(
          shotsDir,
          `landing-${testInfo.project.name}.png`,
        ),
        fullPage: true,
      })
    }
  })

  test('studio loads seed asset and shows HIT evidence', async ({
    page,
  }, testInfo) => {
    await setupBackend(page)
    await page.goto('/studio')
    await expect(page.getByTestId('studio-page')).toBeVisible()

    // Wait for seed image from B2 (HIT path, no provider)
    await expect(page.getByTestId('studio-image')).toBeVisible({
      timeout: 60_000,
    })
    await expect(page.getByTestId('chip-hit')).toBeVisible({
      timeout: 30_000,
    })
    await expect(page.getByTestId('chip-verified')).toBeVisible({
      timeout: 30_000,
    })
    await expect(page.getByText('Loading run history…')).toHaveCount(0)
    await expect(page.getByTestId('generate-btn')).toBeEnabled()
    await expect(page.getByTestId('check-cache-btn')).toBeEnabled()

    const scrollWidth = await page.evaluate(
      () => document.documentElement.scrollWidth,
    )
    const clientWidth = await page.evaluate(
      () => document.documentElement.clientWidth,
    )
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 1)

    if (liveProof) {
      await page.screenshot({
        path: path.join(shotsDir, `studio-seed-${testInfo.project.name}.png`),
        fullPage: true,
      })
    }
  })

  test('receipt page loads verified seed run', async ({ page }, testInfo) => {
    await setupBackend(page)
    const runId = '3a6e355e-84ee-4049-9a51-96962a5b11b7'
    await page.goto(`/runs/${runId}`)
    await expect(page.getByText('Lineage and integrity')).toBeVisible()
    await expect(page.getByTestId('chip-completed')).toBeVisible({
      timeout: 60_000,
    })
    await expect(page.getByTestId('chip-verified')).toBeVisible()
    await expect(page.getByText('Loading receipt…')).toHaveCount(0)

    if (liveProof) {
      await page.screenshot({
        path: path.join(shotsDir, `receipt-${testInfo.project.name}.png`),
        fullPage: true,
      })
    }
  })

  test('landing CTA navigates to studio', async ({ page }) => {
    await installMockBackend(page)
    await page.goto('/')
    await page.getByTestId('hero-open-studio').click()
    await expect(page).toHaveURL(/\/studio/)
    await expect(page.getByTestId('studio-page')).toBeVisible()
  })

  test('mint new key clears stale HIT proof', async ({ page }) => {
    await installMockBackend(page)
    await page.goto('/studio')
    await expect(page.getByTestId('studio-image')).toBeVisible({
      timeout: 60_000,
    })
    await expect(page.getByTestId('chip-hit')).toBeVisible()

    await page.getByTestId('mint-key-btn').click()

    await expect(page.getByTestId('chip-hit')).toHaveCount(0)
    await expect(page.getByTestId('studio-image')).toHaveCount(0)
    await expect(page.getByTestId('chip-ready-to-generate')).toBeVisible()
    await expect(page.getByTestId('studio-message')).toContainText(
      /Nothing is stored for it yet/i,
    )
    await expect(page.getByTestId('check-cache-btn')).toBeDisabled()
  })

  test('failed history run loads receipt without generation', async ({ page }) => {
    const state = await installMockBackend(page)
    await page.goto('/studio')
    await expect(page.getByText('demo/failed.png')).toBeVisible()

    const failedRun = page
      .getByRole('listitem')
      .filter({ hasText: 'demo/failed.png' })
    await failedRun.getByRole('button', { name: 'Load' }).click()

    await expect(page.getByTestId('studio-message')).toContainText(
      /No generation was retried/i,
    )
    expect(state.generationRequests).toBe(0)
  })

  test('provider failure keeps retry available after receipt verification', async ({
    page,
  }) => {
    await installMockBackend(page, { generationFails: true })
    await page.goto('/studio')
    await expect(page.getByTestId('studio-image')).toBeVisible()
    await page.getByTestId('mint-key-btn').click()
    await page.getByTestId('generate-btn').click()

    await expect(page.getByTestId('retry-btn')).toBeVisible()
    await expect(page.getByTestId('chip-verifying')).toHaveCount(0)
  })

  test('generation access code gates paid requests', async ({ page }) => {
    const state = await installMockBackend(page, {
      generationAuthRequired: true,
    })
    await page.goto('/studio')
    await expect(page.getByTestId('studio-image')).toBeVisible()
    await page.getByTestId('mint-key-btn').click()

    await expect(page.getByTestId('generate-btn')).toBeDisabled()
    await page.getByTestId('generation-access-code').fill('wrong-code')
    await page.getByTestId('generate-btn').click()
    await expect(page.getByTestId('studio-message')).toContainText(
      /not accepted/i,
    )
    expect(state.generationRequests).toBe(0)

    await page.getByTestId('generation-access-code').fill('demo-access')
    await page.getByTestId('retry-btn').click()
    await expect(page.getByTestId('chip-miss-generated')).toBeVisible()
    expect(state.generationRequests).toBe(1)
  })

  test('documentation supports search, deep links, and diagrams', async ({
    page,
  }) => {
    await installMockBackend(page)
    await page.goto('/docs')
    await expect(
      page.getByRole('heading', { level: 1, name: 'Qavelys documentation' }),
    ).toBeVisible()
    await expect(page.locator('.docs-diagram svg')).toBeVisible({
      timeout: 30_000,
    })

    const mobile = (page.viewportSize()?.width ?? 1280) < 1024
    if (mobile) {
      await page
        .getByRole('button', { name: 'Browse documentation' })
        .click()
    }
    const search = page.getByRole('searchbox', {
      name: 'Search documentation',
    })
    await search.fill('status codes')
    await expect(
      page.getByRole('link', { name: 'Errors and rate limits' }),
    ).toBeVisible()
    await search.fill('read-only production QA')
    await expect(
      page.getByRole('link', { name: 'QA command line' }),
    ).toBeVisible()
    await page.getByRole('link', { name: 'QA command line' }).click()
    await expect(page).toHaveURL(/\/docs\/cli$/)
    await expect(
      page.getByRole('heading', { level: 1, name: 'QA command line' }),
    ).toBeVisible()
    await page.goto('/docs')
    if (mobile) {
      await page
        .getByRole('button', { name: 'Browse documentation' })
        .click()
    }
    await search.fill('')

    await page
      .getByRole('link', { name: 'HTTP API', exact: true })
      .click()
    await expect(page).toHaveURL(/\/docs\/api$/)
    await expect(
      page.getByRole('heading', { level: 1, name: 'HTTP API' }),
    ).toBeVisible()

    await page.goto('/docs/architecture')
    await expect(
      page.getByRole('heading', { level: 1, name: 'Architecture' }),
    ).toBeVisible()
    const { scrollWidth, clientWidth } = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
    }))
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 1)
  })

  test('shared accessibility and trust landmarks are present', async ({
    page,
  }) => {
    await installMockBackend(page)

    for (const path of ['/', '/studio', '/docs']) {
      await page.goto(path)
      await expect(page.locator('a[href="#main-content"]')).toHaveText(
        'Skip to main content',
      )
      await expect(page.locator('main#main-content')).toHaveCount(1)
      await expect(page.getByRole('contentinfo')).toHaveCount(1)
      await expect(
        page.getByRole('navigation', { name: 'Footer' }),
      ).toBeVisible()
    }
  })

  test('page titles and unknown routes describe the current screen', async ({
    page,
  }) => {
    await installMockBackend(page)

    await page.goto('/studio')
    await expect(page).toHaveTitle('Qavelys · Origin Studio')

    await page.goto('/docs')
    await expect(page).toHaveTitle('Qavelys · Documentation')

    await page.goto('/route-that-does-not-exist')
    await expect(page).toHaveTitle('Qavelys · Page not found')
    await expect(
      page.getByRole('heading', { name: 'This route doesn’t exist.' }),
    ).toBeVisible()
  })

  test('generation access and documentation search expose field metadata', async ({
    page,
  }) => {
    await installMockBackend(page, { generationAuthRequired: true })
    await page.goto('/studio')
    const accessCode = page.getByLabel('Generation access')
    await expect(accessCode).toHaveAttribute('name', 'generation-access-code')
    await expect(accessCode).toHaveAttribute('autocomplete', 'current-password')

    await page.goto('/docs')
    if ((page.viewportSize()?.width ?? 1280) < 1024) {
      await page
        .getByRole('button', { name: 'Browse documentation' })
        .click()
    }
    const search = page.getByRole('searchbox', {
      name: 'Search documentation',
    })
    await expect(search).toHaveAttribute('name', 'documentation-search')
  })
})
