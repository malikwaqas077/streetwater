import { defineConfig } from '@playwright/test'

export default defineConfig({
  workers: 2,
  testDir: 'e2e',
  timeout: 150_000,
  use: {
    launchOptions: { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'], ...(process.env.PW_CHROME ? { executablePath: process.env.PW_CHROME } : {}) },
    baseURL: process.env.STREETWATER_URL ?? 'http://127.0.0.1:8522/streetwater/',
    viewport: { width: 1440, height: 900 },
  },
  reporter: 'list',
})
