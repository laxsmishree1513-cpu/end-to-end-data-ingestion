import { expect, test } from '@playwright/test'

const password = 'PlaywrightSecurePassword123!'

async function registerAndLogin(page) {
  const email = `playwright-${Date.now()}-${Math.random().toString(16).slice(2)}@example.test`
  await page.goto('/register')
  await page.getByLabel('Full name').fill('Playwright Tester')
  await page.getByLabel('Email address').fill(email)
  await page.locator('input[autocomplete="new-password"]').nth(0).fill(password)
  await page.locator('input[autocomplete="new-password"]').nth(1).fill(password)
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page.getByText('Account created. You can sign in now.')).toBeVisible()
  await expect(page).toHaveURL(/\/login$/)
  await page.getByLabel('Email address').fill(email)
  await page.locator('input[autocomplete="current-password"]').fill(password)
  await page.getByRole('button', { name: /Sign in/ }).click()
  await expect(page).toHaveURL(/\/dashboard$/)
  return email
}

test('protects workspace routes and enforces the registration password minimum', async ({ page }) => {
  await page.goto('/history')
  await expect(page).toHaveURL(/\/login$/)
  await page.goto('/register')
  await expect(page.locator('input[autocomplete="new-password"]').nth(0)).toHaveAttribute('minlength', '15')
  await expect(page.locator('input[autocomplete="new-password"]').nth(1)).toHaveAttribute('minlength', '15')
  await registerAndLogin(page)
  await page.reload()
  await expect(page).toHaveURL(/\/dashboard$/)
  await expect(page.getByRole('heading', { name: 'Good to have you back' })).toBeVisible()
})

test('previews, runs, downloads, repeats, and deletes an execution from the browser', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', error => pageErrors.push(error.message))
  await registerAndLogin(page)
  await page.goto('/pipeline')

  const csv = [
    'record_id,amount,category',
    'A001,10,Alpha',
    'B002,not-a-number,Beta',
    'C003,12.5,alpha',
  ].join('\n')
  await page.locator('input[type="file"]').setInputFiles({
    name: 'playwright-public-flow.csv',
    mimeType: 'text/csv',
    buffer: Buffer.from(csv),
  })
  await expect(page.getByText('Data preview')).toBeVisible()
  await expect(page.getByText('Source profile')).toBeVisible()
  await page.locator('.form-grid input').fill('playwright_frontend_flow')
  await page.getByRole('button', { name: /Run ETL pipeline/ }).click()
  await expect(page.getByRole('heading', { name: 'Pipeline complete' })).toBeVisible()
  await page.getByRole('button', { name: /Rejected/ }).click()
  await expect(page.getByRole('cell', { name: /Invalid numeric value in amount/ })).toBeVisible()

  for (const kind of ['cleaned', 'rejected']) {
    await page.getByRole('button', { name: new RegExp(kind, 'i') }).first().click()
    const download = page.waitForEvent('download')
    await page.getByRole('button', { name: `Download ${kind}` }).click()
    expect((await download).suggestedFilename()).toBeTruthy()
  }
  const reportDownload = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Summary report' }).click()
  expect((await reportDownload).suggestedFilename()).toContain('report.json')

  await page.goto('/pipeline')
  await page.locator('input[type="file"]').setInputFiles({
    name: 'playwright-public-flow.csv',
    mimeType: 'text/csv',
    buffer: Buffer.from(csv),
  })
  await page.locator('.form-grid input').fill('playwright_frontend_flow')
  await page.getByRole('button', { name: /Run ETL pipeline/ }).click()
  await expect(page.getByRole('heading', { name: 'Pipeline complete' })).toBeVisible()
  await expect(page.getByText('2 already existed')).toBeVisible()

  await page.goto('/history')
  const runRows = page.getByRole('row').filter({ hasText: 'playwright-public-flow.csv' })
  await expect(runRows).toHaveCount(2)
  page.once('dialog', dialog => dialog.accept())
  await runRows.first().getByRole('button', { name: 'Delete execution playwright-public-flow.csv' }).click()
  await expect(runRows).toHaveCount(1)
  expect(pageErrors).toEqual([])
})

test('keeps the login page within common viewport widths', async ({ page }) => {
  for (const width of [360, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 })
    await page.goto('/login')
    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      content: document.documentElement.scrollWidth,
    }))
    expect(dimensions.content, `horizontal overflow at ${width}px`).toBeLessThanOrEqual(dimensions.viewport)
  }
})
