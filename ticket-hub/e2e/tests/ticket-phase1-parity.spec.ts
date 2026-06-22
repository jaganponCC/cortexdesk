import { test, expect } from "@playwright/test";
import { getSiteOrigin } from "../helpers/workspace";
import {
  bulkUpdateTickets,
  createTicket,
  deleteTicket,
  getLifecycleContext,
  logTicketTime,
  updateLifecycleFields,
  addTicketTag,
} from "../helpers/ticket-hub-api";
import { testSubject } from "../helpers/test-data";

test.describe.configure({ mode: "serial" });

test.describe("Phase 1 — lifecycle & time tracking API", () => {
  let ticketA = "";
  let ticketB = "";

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    ticketA = await createTicket(request, origin, {
      subject: testSubject("Phase1 A"),
      description: "Phase 1 parity ticket A",
    });
    ticketB = await createTicket(request, origin, {
      subject: testSubject("Phase1 B"),
      description: "Phase 1 parity ticket B",
    });
    await request.dispose();
  });

  test("updates lifecycle planning fields", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const due = new Date();
    due.setDate(due.getDate() + 5);
    const dueStr = due.toISOString().slice(0, 10);

    const ctx = await updateLifecycleFields(request, origin, ticketA, {
      due_date: dueStr,
      weight: 5,
      health_status: "On Track",
      is_confidential: 1,
      time_estimate: 3,
    });
    expect(ctx.weight).toBe(5);
    expect(ctx.health_status).toBe("On Track");
    expect(ctx.time_estimate).toBe(3);
    await request.dispose();
  });

  test("adds tag, link, and time log", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    await addTicketTag(request, origin, ticketA, "phase1-e2e");
    await callMethodLink(request, origin, ticketA, ticketB);
    await logTicketTime(request, origin, ticketA, 0.5, "E2E time entry");

    const ctx = await getLifecycleContext(request, origin, ticketA);
    expect(ctx.tags).toContain("phase1-e2e");
    expect(ctx.links.length).toBeGreaterThan(0);
    expect(ctx.time_summary.time_logged).toBeGreaterThanOrEqual(0.5);
    await request.dispose();
  });

  test("bulk updates priority", async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const result = await bulkUpdateTickets(request, origin, [ticketA, ticketB], {
      priority: "High",
    });
    expect(result.count).toBe(2);
    await request.dispose();
  });

  test.afterAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    for (const id of [ticketA, ticketB]) {
      if (!id) continue;
      try {
        await deleteTicket(request, origin, id);
      } catch {
        /* ignore */
      }
    }
    await request.dispose();
  });
});

async function callMethodLink(
  request: import("@playwright/test").APIRequestContext,
  origin: string,
  source: string,
  target: string
) {
  const { callMethod } = await import("../helpers/frappe-api");
  return callMethod(request, origin, "helpdesk.api.ticket_lifecycle.add_ticket_link", {
    source_ticket: source,
    target_ticket: target,
    link_type: "relates to",
  });
}

test.describe("Phase 1 — lifecycle panel UI", () => {
  let ticketId = "";

  test.beforeAll(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    ticketId = await createTicket(request, origin, {
      subject: testSubject("Phase1 UI"),
      description: "Lifecycle panel UI smoke",
    });
    await request.dispose();
  });

  test("lifecycle panel renders on ticket detail", async ({ page }) => {
    await page.goto(`tickets/${ticketId}`);
    await expect(page.getByText(/lifecycle & time/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByLabel(/due date/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /save planning fields/i })).toBeVisible();
  });

  test("ticket list shows overdue filter and export", async ({ page }) => {
    await page.goto("");
    await expect(page.getByLabel(/overdue only/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /export csv/i })).toBeVisible();
  });

  test("dashboard shows time log export", async ({ page }) => {
    await page.goto("dashboard");
    await expect(page.getByRole("button", { name: /export time logs/i })).toBeVisible({
      timeout: 15_000,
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
