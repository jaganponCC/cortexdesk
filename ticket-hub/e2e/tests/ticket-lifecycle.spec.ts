import { test, expect } from "@playwright/test";
import { TicketCreatePage } from "../pages/TicketCreatePage";
import { TicketDetailPage } from "../pages/TicketDetailPage";
import { testSubject } from "../helpers/test-data";
import { getSiteOrigin } from "../helpers/workspace";
import {
  createTicket,
  deleteTicket,
  getAssignableAgents,
  getTicket,
} from "../helpers/ticket-hub-api";

test.describe.configure({ mode: "serial" });

test.describe("Ticket lifecycle", () => {
  const subject = testSubject("E2E Ticket");
  let ticketId = "";

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ctx = await import("../helpers/workspace").then((m) =>
      m.ensureWorkspace(request, origin)
    );
    expect(ctx.is_in_workspace).toBeTruthy();
    await request.dispose();
  });

  test.beforeEach(async ({ page }) => {
    page.on("dialog", (dialog) => dialog.accept());
  });

  test("creates a ticket via UI", async ({ page }) => {
    const createPage = new TicketCreatePage(page);
    await createPage.goto();
    await createPage.fillForm({
      subject,
      description: "Automated lifecycle test — create step.",
      priority: "Medium",
    });
    await createPage.submit();

    const match = page.url().match(/tickets\/(\d+)/);
    expect(match).toBeTruthy();
    ticketId = match![1];

    const detail = new TicketDetailPage(page);
    await detail.expectSubject(subject);
  });

  test("edits status and priority", async ({ page, playwright }) => {
    test.skip(!ticketId, "Ticket not created");
    const detail = new TicketDetailPage(page);
    await detail.goto(ticketId);
    await detail.applyChanges({ status: "Replied", priority: "High" });
    await page.waitForTimeout(1_500);

    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ticket = await getTicket(request, origin, ticketId);
    const status = ticket.status ?? ticket.doc?.status ?? "";
    expect(String(status).toLowerCase()).toMatch(/replied/);
    await request.dispose();
  });

  test("adds internal note and customer comment", async ({ page }) => {
    test.skip(!ticketId, "Ticket not created");
    const detail = new TicketDetailPage(page);
    await detail.goto(ticketId);
    await detail.sendInternalNote("E2E internal note for agents.");
    await detail.expectActivityContains("E2E internal note");
    await detail.sendComment("E2E customer-facing comment.");
    await detail.expectActivityContains("E2E customer-facing comment");
  });

  test("assigns and reassigns an agent", async ({ page, playwright }) => {
    test.skip(!ticketId, "Ticket not created");
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const agents = await getAssignableAgents(request, origin, ticketId);
    expect(agents.length).toBeGreaterThan(0);
    const agent = agents[0];
    await request.dispose();

    const detail = new TicketDetailPage(page);
    await detail.goto(ticketId);
    await detail.assignAgent(agent.agent_name || agent.name);
    await page.getByText(agent.name).or(page.getByText(agent.agent_name || "")).first().waitFor({
      timeout: 15_000,
    });

    if (agents.length > 1) {
      await detail.unassignFirstAssignee();
      const next = agents[1];
      await detail.assignAgent(next.agent_name || next.name);
    }
  });

  test("closes the ticket", async ({ page, playwright }) => {
    test.skip(!ticketId, "Ticket not created");
    const detail = new TicketDetailPage(page);
    await detail.goto(ticketId);
    await detail.closeTicket();
    await page.getByText(/closed/i).first().waitFor({ timeout: 15_000 });

    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const ticket = await getTicket(request, origin, ticketId);
    const status = ticket.status || ticket.doc?.status;
    expect(String(status).toLowerCase()).toContain("closed");
    await request.dispose();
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
      /* closed tickets may already be archived */
    }
    await request.dispose();
  });
});

test.describe("Ticket API create", () => {
  test("creates and deletes a ticket via API", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const subject = testSubject("E2E API");
    const id = await createTicket(request, origin, {
      subject,
      description: "API-only ticket for delete coverage.",
    });
    expect(id).toMatch(/^\d+$/);
    await deleteTicket(request, origin, id);
    await request.dispose();
  });
});
