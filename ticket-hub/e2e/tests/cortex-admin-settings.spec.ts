import { test, expect } from "@playwright/test";
import { callMethod } from "../helpers/frappe-api";
import { AUTH_FILES } from "../helpers/auth-paths";
import { getSiteOrigin } from "../helpers/workspace";
import { SETTINGS_PAGES } from "../helpers/settings-pages";

test.describe("Cortex org admin settings access", () => {
  test.use({ storageState: AUTH_FILES.platformAdmin });

  test("platform admin has super admin and ticket settings flags", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });
    const ctx = await callMethod(request, origin, "helpdesk.api.tenant.get_workspace_context");
    expect(ctx.is_super_admin).toBeTruthy();
    expect(ctx.can_manage_ticket_statuses).toBeTruthy();
    expect(ctx.can_manage_ticket_form_fields).toBeTruthy();
    expect(ctx.can_access_organisations_nav).toBeFalsy();
    await request.dispose();
  });

  test("members and settings pages load for platform admin", async ({ page }) => {
    await page.goto("members");
    await expect(page.getByRole("heading", { name: /members/i })).toBeVisible({
      timeout: 30_000,
    });

    for (const setting of SETTINGS_PAGES) {
      await page.goto(setting.path);
      await expect(page.getByText(setting.marker).first()).toBeVisible({ timeout: 30_000 });
      await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
    }
  });
});
