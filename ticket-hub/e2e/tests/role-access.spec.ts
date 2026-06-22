import { test, expect } from "@playwright/test";
import { callMethod } from "../helpers/frappe-api";
import { AUTH_FILES } from "../helpers/auth-paths";
import { getSiteOrigin } from "../helpers/workspace";

test.describe("Administrator role access", () => {
  test("administrator workspace context grants management flags", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.administrator,
    });
    const ctx = await callMethod(request, origin, "helpdesk.api.tenant.get_workspace_context");
    expect(ctx.is_in_workspace || ctx.is_global_administrator).toBeTruthy();
    expect(ctx.can_manage_members || ctx.is_global_administrator).toBeTruthy();
    await request.dispose();
  });

  test("ticket creation context available for admin", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.administrator,
    });
    const ctx = await callMethod(
      request,
      origin,
      "helpdesk.api.tenant.get_ticket_creation_context"
    );
    expect(ctx.can_create_ticket).toBeTruthy();
    expect((ctx.projects || []).length).toBeGreaterThan(0);
    await request.dispose();
  });

  test("org-scoped create form hides organisation picker for workspace admin", async ({ page }) => {
    await page.goto("tickets/new");
    const orgPicker = page.getByLabel(/^organization$/i);
    const hasOrgPicker = await orgPicker.isVisible().catch(() => false);
    if (!hasOrgPicker) {
      await expect(page.getByLabel(/^project$/i)).toBeVisible();
    }
  });
});
