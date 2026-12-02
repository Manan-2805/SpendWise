import { defineConfig, devices } from '@playwright/test'

const stackUrl = process.env.SPENDWISE_E2E_BASE_URL
const port = Number(process.env.SPENDWISE_E2E_PORT ?? 3000)
const testUrl = `http://localhost:${port}`

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: stackUrl ?? testUrl,
    colorScheme: 'light',
    trace: 'off',
    video: 'off',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: stackUrl ? undefined : {
    command: `npm run dev -- --port ${port}`,
    url: testUrl,
    reuseExistingServer: false,
    timeout: 30_000,
  },
})
