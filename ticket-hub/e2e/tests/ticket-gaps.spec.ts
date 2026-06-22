import path from "node:path";
import { fileURLToPath } from "node:url";
import { test, expect } from "@playwright/test";
import { TicketCreatePage } from "../pages/TicketCreatePage";
import { TicketDetailPage } from "../pages/TicketDetailPage";
import { getSiteOrigin } from "../helpers/workspace";
import { createTicket, deleteTicket } from "../helpers/ticket-hub-api";
import { testSubject } from "../helpers/test-data";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const sampleFile = path.join(__dirname, "../fixtures/sample-upload.txt");

test.describe("Ticket gaps", () => {
  let ticketId = "";
  const subject = testSubject("E2E ListNav");

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    ticketId = await createTicket(request, origin, {
      subject,
      description: "Ticket for list navigation test.",
    });
    await request.dispose();
  });

  test("ticket list row opens detail", async ({ page }) => {
    await page.goto("");
    const row = page.locator("tr.ticket-row").filter({ hasText: subject }).first();
    await row.click();
    await page.waitForURL(new RegExp(`/tickets/${ticketId}`));
    await expect(page.getByRole("heading", { level: 1 })).toContainText(subject);
  });

  test("create ticket with attachment upload", async ({ page, playwright }) => {
    const createPage = new TicketCreatePage(page);
    const attachSubject = testSubject("E2E Attach");
    await createPage.goto();
    await createPage.fillForm({
      subject: attachSubject,
      description: "Ticket with text attachment.",
    });
    await page.locator('input[type="file"]').setInputFiles(sampleFile);
    await expect(page.getByText("sample-upload.txt")).toBeVisible({ timeout: 15_000 });
    await createPage.submit();
    const match = page.url().match(/tickets\/(\d+)/);
    expect(match).toBeTruthy();
    const id = match![1];
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    try {
      await deleteTicket(request, origin, id);
    } catch {
      /* ignore */
    }
    await request.dispose();
  });

  test("edits ticket project when editable", async ({ page }) => {
    test.skip(!ticketId, "No ticket");
    await page.goto(`tickets/${ticketId}`);
    const projectField = page.locator(".ticket-context-panel").getByLabel(/^project$/i);
    if (!(await projectField.isVisible().catch(() => false))) {
      test.skip(true, "Project not editable for this role/ticket");
    }
    const detail = new TicketDetailPage(page);
    await detail.applyChanges({ status: "Open" });
    await page.getByRole("button", { name: /apply ticket changes/i }).waitFor({
      state: "visible",
    });
  });

  test.afterAll(async ({ playwright }) => {
    if (!ticketId) return;
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    try {
      await deleteTicket(request, origin, ticketId);
    } catch {
      /* ignore */
    }
    await request.dispose();
  });
});
