import { test, expect } from "@playwright/test";
import { TicketHubPage } from "../pages/TicketHubPage";

const MAIN_ROUTES: { link: RegExp; path: RegExp; marker: RegExp }[] = [
  { link: /^tickets$/i, path: /\/ticket_hub\/?$/, marker: /tickets/i },
  { link: /dashboard/i, path: /dashboard/, marker: /dashboard/i },
  { link: /projects/i, path: /projects/, marker: /projects/i },
  { link: /knowledge base/i, path: /kb/, marker: /knowledge|article/i },
];

const ADMIN_ROUTES: { link: RegExp; path: RegExp; marker: RegExp }[] = [
  { link: /workspace|organisations/i, path: /workspace/, marker: /workspace|organisations/i },
  { link: /members/i, path: /members/, marker: /members/i },
  { link: /settings/i, path: /settings/, marker: /settings|profile/i },
];

test.describe("Navigation", () => {
  test("main sidebar links are visible in the drawer", async ({ page }) => {
    const hub = new TicketHubPage(page);
    await hub.goto("");

    const nav = page.getByRole("navigation", { name: /main navigation/i });
    for (const label of ["Tickets", "Dashboard", "Projects", "Knowledge base"]) {
      await expect(nav.getByRole("link", { name: new RegExp(`^${label}$`, "i") })).toBeVisible();
    }
  });

  test("main sidebar routes load without errors", async ({ page }) => {
    const hub = new TicketHubPage(page);
    await hub.goto("");

    for (const route of MAIN_ROUTES) {
      await hub.sidebarLink(route.link).click();
      await expect(page).toHaveURL(route.path);
      await expect(page.getByText(route.marker).first()).toBeVisible();
      await hub.expectNoRpcErrors();
    }
  });

  test("admin sidebar routes load without errors", async ({ page }) => {
    const hub = new TicketHubPage(page);
    await hub.goto("");

    for (const route of ADMIN_ROUTES) {
      await hub.sidebarLink(route.link).click();
      await expect(page).toHaveURL(route.path);
      await expect(page.getByText(route.marker).first()).toBeVisible();
      await hub.expectNoRpcErrors();
    }
  });
});
