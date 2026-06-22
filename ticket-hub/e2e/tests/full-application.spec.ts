import { test, expect } from "@playwright/test";
import { TicketHubPage } from "../pages/TicketHubPage";
import { SETTINGS_PAGES } from "../helpers/settings-pages";

const APPLICATION_MODULES: { path: string; marker: RegExp; label: string }[] = [
  { path: "", label: "Tickets", marker: /tickets/i },
  { path: "dashboard", label: "Dashboard", marker: /dashboard/i },
  { path: "projects", label: "Projects", marker: /projects/i },
  { path: "kb", label: "Knowledge base", marker: /knowledge|article|categor/i },
  { path: "call-logs", label: "Call logs", marker: /call logs/i },
  { path: "workspace", label: "Workspace", marker: /workspace|organisations/i },
  { path: "members", label: "Members", marker: /members/i },
  { path: "contacts", label: "Contacts", marker: /contacts/i },
  { path: "search", label: "Search", marker: /search/i },
  { path: "notifications", label: "Notifications", marker: /notifications/i },
  { path: "tickets/new", label: "Create ticket", marker: /new ticket|subject/i },
  { path: "portal/tickets", label: "Portal tickets", marker: /helpdesk|legacy/i },
  { path: "portal/kb", label: "Portal KB", marker: /helpdesk|legacy/i },
  ...SETTINGS_PAGES.map((p) => ({ path: p.path, label: p.label, marker: p.marker })),
];

test.describe("Full application coverage", () => {
  test("every primary module loads", async ({ page }) => {
    const hub = new TicketHubPage(page);

    for (const mod of APPLICATION_MODULES) {
      await page.goto(mod.path);
      await hub.expectShellVisible();
      await expect(page.getByText(mod.marker).first()).toBeVisible({ timeout: 30_000 });
      await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(0);
    }
  });
});
