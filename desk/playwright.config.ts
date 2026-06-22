import { defineConfig, devices } from "@playwright/test";
import path from "path";
import { fileURLToPath } from "url";
import dotenv from "dotenv";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.join(__dirname, "e2e", ".env") });

const baseURL =
  process.env.E2E_BASE_URL || "http://helpdesk.localhost:8000/helpdesk";
const apiOrigin = baseURL.replace(/\/helpdesk\/?$/, "");

export default defineConfig({
  testDir: "./e2e/tests",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : 1,
  reporter: [["list"], ["html", { open: "never" }]],
  timeout: 120_000,
  expect: { timeout: 15_000 },
  use: {
    baseURL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 15_000,
  },
  projects: [
    {
      name: "setup",
      testDir: "./e2e",
      testMatch: /.*\.setup\.ts/,
    },
    {
      name: "chromium",
      testDir: "./e2e/tests",
      use: {
        ...devices["Desktop Chrome"],
        storageState: path.join(__dirname, "e2e/.auth/agent.json"),
      },
      dependencies: ["setup"],
    },
  ],
  metadata: {
    apiOrigin,
  },
});
