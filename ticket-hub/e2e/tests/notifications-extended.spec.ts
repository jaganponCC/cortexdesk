import { test, expect } from "@playwright/test";

test.describe("Notifications extended", () => {
  test("mark all read button works", async ({ page }) => {
    await page.goto("notifications");
    const markAll = page.getByRole("button", { name: /mark all read/i });
    await markAll.click();
    await expect(page.getByText(/^notifications$/i).first()).toBeVisible();
    await expect(page.getByText(/field not permitted/i)).toHaveCount(0);
  });
});
