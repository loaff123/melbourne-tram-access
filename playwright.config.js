const { defineConfig } = require('@playwright/test');

const local = 'http://127.0.0.1:4321/melbourne-tram-access/';

module.exports = defineConfig({
  testDir: 'tests',
  testMatch: 'demo.spec.js',
  workers: 2,
  use: {
    baseURL: process.env.DEMO_URL || local,
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
    timezoneId: 'Australia/Melbourne',
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'desktop', use: { viewport: { width: 1440, height: 900 } } },
    { name: 'mobile', use: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } },
  ],
  webServer: process.env.DEMO_URL
    ? undefined
    : {
        command: '.venv/bin/python scripts/serve.py',
        url: local,
        reuseExistingServer: false,
        stderr: 'ignore',
      },
});
