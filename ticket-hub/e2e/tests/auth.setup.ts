import { test as setup } from "@playwright/test";
import { authenticateUser } from "../helpers/auth-setup";
import { AUTH_FILES } from "../helpers/auth-paths";

setup("authenticate administrator", async ({ page, playwright }) => {
  await authenticateUser(page, playwright, {
    email: process.env.E2E_AGENT_EMAIL || "Administrator",
    password: process.env.E2E_AGENT_PASSWORD || "admin",
    authFile: AUTH_FILES.administrator,
  });
});
