import { test, expect } from "@playwright/test";

test.describe("Desk customer knowledge base", () => {
  test("loads GitLab-style shell with search", async ({ page }) => {
    await page.goto("/helpdesk/kb-public");
    await expect(page.getByText(/knowledge base/i).first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("desk-kb-search")).toBeVisible();
  });
});
