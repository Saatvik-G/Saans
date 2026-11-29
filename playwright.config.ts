import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:8080",
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "desktop-chromium",
      use: {
        ...devices["Desktop Chrome"],
        channel: process.env.CI ? undefined : "chrome",
        viewport: { width: 1280, height: 800 },
      },
    },
    {
      name: "mobile-chromium",
      use: {
        ...devices["Pixel 7"],
        channel: process.env.CI ? undefined : "chrome",
        viewport: { width: 390, height: 844 },
      },
    },
  ],
  webServer: {
    command: "python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8080",
    url: "http://127.0.0.1:8080/healthz",
    reuseExistingServer: !process.env.CI,
    timeout: 30000,
  },
});
