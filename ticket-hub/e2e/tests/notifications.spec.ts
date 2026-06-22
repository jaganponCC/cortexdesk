import { test, expect } from "@playwright/test";
import { TicketHubPage } from "../pages/TicketHubPage";

test.describe("Notifications", () => {
  test("notifications page loads", async ({ page }) => {
    await page.goto("notifications");
    await expect(page.getByText(/^notifications$/i).first()).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });

  test("notification menu opens and view-all navigates", async ({ page }) => {
    const hub = new TicketHubPage(page);
    await hub.goto("");
    await hub.openNotificationsPage();
    await expect(page).toHaveURL(/notifications/);
  });
});
