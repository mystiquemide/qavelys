import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const shotsDir = path.join(__dirname, '..', '..', 'docs', 'screenshots')

test.describe('Qavelys smoke', () => {
  test('landing shows product story and CTA', async ({ page }, testInfo) => {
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

    await page.screenshot({
      path: path.join(
        shotsDir,
        `landing-${testInfo.project.name}.png`,
      ),
      fullPage: true,
    })
  })

  test('studio loads seed asset and shows HIT evidence', async ({
    page,
  }, testInfo) => {
    await page.goto('/studio')
    await expect(page.getByTestId('studio-page')).toBeVisible()

    // Wait for seed image from B2 (HIT path, no provider)
    await expect(page.getByTestId('studio-image')).toBeVisible({
      timeout: 60_000,
    })
    await expect(page.getByTestId('chip-hit')).toBeVisible({
      timeout: 30_000,
    })
    await expect(page.getByTestId('generate-btn')).toBeEnabled()
    await expect(page.getByTestId('check-cache-btn')).toBeEnabled()

    const scrollWidth = await page.evaluate(
      () => document.documentElement.scrollWidth,
    )
    const clientWidth = await page.evaluate(
      () => document.documentElement.clientWidth,
    )
    expect(scrollWidth).toBeLessThanOrEqual(clientWidth + 1)

    await page.screenshot({
      path: path.join(shotsDir, `studio-seed-${testInfo.project.name}.png`),
      fullPage: true,
    })
  })

  test('receipt page loads verified seed run', async ({ page }, testInfo) => {
    const runId = '3a6e355e-84ee-4049-9a51-96962a5b11b7'
    await page.goto(`/runs/${runId}`)
    await expect(page.getByText('Lineage and integrity')).toBeVisible()
    await expect(page.getByTestId('chip-completed')).toBeVisible({
      timeout: 60_000,
    })
    await expect(page.getByTestId('chip-verified')).toBeVisible()

    await page.screenshot({
      path: path.join(shotsDir, `receipt-${testInfo.project.name}.png`),
      fullPage: true,
    })
  })

  test('landing CTA navigates to studio', async ({ page }) => {
    await page.goto('/')
    await page.getByTestId('hero-open-studio').click()
    await expect(page).toHaveURL(/\/studio/)
    await expect(page.getByTestId('studio-page')).toBeVisible()
  })

  test('mint new key clears stale HIT proof', async ({ page }) => {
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
      /Nothing loaded for this key/i,
    )
  })
})

