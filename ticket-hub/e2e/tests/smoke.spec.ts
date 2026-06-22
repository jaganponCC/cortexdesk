import { test, expect } from "@playwright/test";
import { TicketHubPage } from "../pages/TicketHubPage";
import { SETTINGS_PAGES } from "../helpers/settings-pages";

const SMOKE_ROUTES = [
  "",
  "dashboard",
  "tickets/new",
  "projects",
  "members",
  "contacts",
  "search",
  "notifications",
  "workspace",
  "call-logs",
  "kb",
  ...SETTINGS_PAGES.map((p) => p.path),
];

test.describe("TicketFlow smoke", () => {
  test("loads shell and primary navigation", async ({ page }) => {
    const hub = new TicketHubPage(page);
    await page.goto("");
    await hub.expectShellVisible();
    await expect(page.getByText(/tickets/i).first()).toBeVisible();
    await expect(page.getByText(/settings/i).first()).toBeVisible();
  });

  test("workspace context API succeeds", async ({ playwright }) => {
    const origin = test.info().project.metadata.siteOrigin as string;
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const { callMethod } = await import("../helpers/frappe-api");
    const data = await callMethod(
      request,
      origin,
      "helpdesk.api.tenant.get_workspace_context"
    );
    expect(data).toBeTruthy();
    await request.dispose();
  });

  test("critical routes load without RPC errors", async ({ page }) => {
    const hub = new TicketHubPage(page);
    for (const path of SMOKE_ROUTES) {
      await page.goto(path);
      await hub.expectShellVisible();
      await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
    }
  });
});
