import { test as setup } from "@playwright/test";
import { authenticateUser } from "../helpers/auth-setup";
import { AUTH_FILES } from "../helpers/auth-paths";

const demoPassword = process.env.E2E_DEMO_PASSWORD || "admin";
const firecontrolOrg =
  process.env.E2E_FIRECONTROL_ORG || "Fire Control services limited";

setup("authenticate platform admin", async ({ page, playwright }) => {
  await authenticateUser(page, playwright, {
    email: process.env.E2E_PLATFORM_ADMIN_EMAIL || "platform@firecontrol.com",
    password: process.env.E2E_PLATFORM_ADMIN_PASSWORD || demoPassword,
    authFile: AUTH_FILES.platformAdmin,
    workspaceOrganization: firecontrolOrg,
  });
});

setup("authenticate org-scoped agent", async ({ page, playwright }) => {
  await authenticateUser(page, playwright, {
    email: process.env.E2E_ORG_AGENT_EMAIL || "agent@firecontrol.com",
    password: process.env.E2E_ORG_AGENT_PASSWORD || demoPassword,
    authFile: AUTH_FILES.orgAgent,
    preferMemberOrg: true,
  });
});
