import { defineConfig, devices } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";
import dotenv from "dotenv";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.join(__dirname, "e2e", ".env") });

const baseURL =
  process.env.E2E_BASE_URL?.replace(/\/?$/, "/") ||
  "http://cortexdesk.localhost:8000/ticket_hub/";
const siteOrigin = baseURL.replace(/\/ticket_hub\/?$/, "");

export default defineConfig({
  testDir: "./e2e/tests",
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,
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
    { name: "setup", testMatch: /auth\.setup\.ts/ },
    { name: "setup-roles", testMatch: /roles\.setup\.ts/, dependencies: ["setup"] },
    {
      name: "chromium",
      testIgnore: [
        /auth-session\.spec\.ts/,
        /role-access-multi\.spec\.ts/,
        /ticket-form-fields\.spec\.ts/,
        /ticket-priorities-types\.spec\.ts/,
        /ticket-list-features\.spec\.ts/,
        /kb-delete\.spec\.ts/,
      ],
      use: {
        ...devices["Desktop Chrome"],
        storageState: path.join(__dirname, "e2e/.auth/agent.json"),
      },
      dependencies: ["setup"],
    },
    {
      name: "role-access",
      testMatch:
        /role-access-multi\.spec\.ts|ticket-form-fields\.spec\.ts|ticket-builtin-fields\.spec\.ts|ticket-project-members\.spec\.ts|ticket-priorities-types\.spec\.ts|ticket-list-features\.spec\.ts|kb-publish\.spec\.ts|kb-delete\.spec\.ts|kb-gitlab-complete\.spec\.ts|cortex-admin-settings\.spec\.ts/,
      use: { ...devices["Desktop Chrome"] },
      dependencies: ["setup-roles"],
    },
    {
      name: "auth-session",
      testMatch: /auth-session\.spec\.ts/,
      use: {
        ...devices["Desktop Chrome"],
        storageState: path.join(__dirname, "e2e/.auth/agent.json"),
      },
      dependencies: ["chromium", "role-access"],
    },
  ],
  metadata: { siteOrigin },
});
