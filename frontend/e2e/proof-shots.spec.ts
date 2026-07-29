/**
 * Extra proof captures for submission (HIT cache check UI).
 * Run with: npx playwright test e2e/proof-shots.spec.ts --project=desktop
 */
import { expect, test } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { installMockBackend } from './mock-backend'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const shotsDir = path.join(__dirname, '..', '..', 'docs', 'screenshots')

test('studio check-cache stays HIT on seed key', async ({ page }, testInfo) => {
  if (process.env.LIVE_PROOF !== '1') await installMockBackend(page)
  await page.goto('/studio')
  await expect(page.getByTestId('studio-image')).toBeVisible({
    timeout: 60_000,
  })
  await expect(page.getByTestId('chip-hit')).toBeVisible()

  await page.getByTestId('check-cache-btn').click()
  await expect(page.getByTestId('chip-hit')).toBeVisible({ timeout: 60_000 })
  await expect(page.getByTestId('chip-verified')).toBeVisible({
    timeout: 60_000,
  })
  await expect(page.getByText('Loading run history…')).toHaveCount(0)
  await expect(page.getByTestId('studio-message')).toContainText(/HIT|B2/i)

  if (process.env.LIVE_PROOF === '1') {
    await page.screenshot({
      path: path.join(
        shotsDir,
        `studio-cache-hit-${testInfo.project.name}.png`,
      ),
      fullPage: true,
    })
  }
})
