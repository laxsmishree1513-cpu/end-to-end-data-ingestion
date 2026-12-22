import { defineConfig, devices } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'

const testData = mkdtempSync(join(tmpdir(), 'etl-studio-playwright-'))
const sqliteUrl = name => `sqlite:///${resolve(testData, name).replaceAll('\\', '/')}`
const python = process.env.PYTHON || 'python'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? 'github' : 'list',
  use: {
    baseURL: 'http://localhost:5174',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    ...devices['Desktop Chrome'],
  },
  webServer: [
    {
      command: `${python} -m uvicorn backend.main:app --host localhost --port 8001`,
      cwd: resolve('..'),
      url: 'http://localhost:8001/api/health',
      timeout: 120_000,
      reuseExistingServer: false,
      env: {
        ...process.env,
        DATA_DIR: testData,
        META_DATABASE_URL: sqliteUrl('metadata.sqlite3'),
        ETL_SQLITE_URL: sqliteUrl('destination.sqlite3'),
        JWT_SECRET: 'playwright-test-only-secret-0123456789abcdef',
        COOKIE_SECURE: 'false',
        FRONTEND_ORIGINS: 'http://localhost:5174',
      },
    },
    {
      command: 'npm run dev -- --host localhost --port 5174 --strictPort',
      cwd: resolve('.'),
      url: 'http://localhost:5174',
      timeout: 120_000,
      reuseExistingServer: false,
      env: { ...process.env, VITE_API_URL: 'http://localhost:8001/api' },
    },
  ],
})
