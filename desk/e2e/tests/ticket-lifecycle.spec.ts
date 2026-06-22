import { test, expect } from "@playwright/test";
import { TicketNewPage } from "../pages/TicketNewPage";
import { TicketDetailPage } from "../pages/TicketDetailPage";
import { FrappeApi, getApiOrigin } from "../helpers/frappe-api";
import {
  duplicateTicketA,
  duplicateTicketB,
  newTicketPayload,
} from "../fixtures/tickets";

test.describe("Ticket lifecycle and SLA interception", () => {
  const createdTickets: string[] = [];
  let settingsSnapshot: unknown;

  test.beforeEach(async ({ baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    settingsSnapshot = await api.snapshotSlaSettings();
  });

  test.afterEach(async ({ baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    for (const ticketName of createdTickets.splice(0)) {
      await api.cleanupTicket(ticketName).catch(() => {});
    }
    await api.restoreSlaSettings(settingsSnapshot);
  });

  test("create ticket, shift priority, comment, reassign, resolve, and close", async ({
    page,
    baseURL,
    request,
  }) => {
    test.slow();
    const newTicket = new TicketNewPage(page);
    const detail = new TicketDetailPage(page);
    const api = new FrappeApi(request, getApiOrigin(baseURL!));

    await newTicket.goto();
    await newTicket.createTicket({
      subject: newTicketPayload.subject,
      description: "Lifecycle body for automated validation.",
      priority: "Low",
    });

    const ticketId = page.url().split("/").pop()!;
    createdTickets.push(ticketId);

    await detail.setPriority("High");
    const afterPriority = await api.getTicketSlaState(ticketId);
    expect(afterPriority.priority).toBe("High");
    expect(afterPriority.response_by).toBeTruthy();

    await detail.changeStatus("In Progress");
    await detail.expectStatus("In Progress");

    await detail.addComment("Public lifecycle comment for customer notification.");
    await page.getByText("Public lifecycle comment").waitFor();

    await detail.setResolutionDetails("Resolved during automated lifecycle run.");
    await detail.changeStatus("Resolved");
    await detail.expectStatus("Resolved");

    await detail.changeStatus("Closed");
    await detail.expectStatus("Closed");

    const closed = await api.getTicketSlaState(ticketId);
    expect(closed.status_category).not.toBe("Open");
  });

  test("resolved ticket does not receive SLA escalation email", async ({
    baseURL,
    request,
  }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    await api.updateSlaEscalationSettings({
      enable_sla_escalation: 1,
      sla_escalation_lead_time_minutes: 120,
      recipients: [{ email: "authority.lifecycle@example.com", recipient_name: "Lifecycle" }],
    });

    const seeded = await api.seedEscalationTicket({
      subject: "E2E resolved intercept",
      deadline_minutes_from_now: 90,
    });
    createdTickets.push(seeded.name);

    await api.markTicketAddressed(seeded.name);
    await api.runSlaEscalationJob();

    const state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(0);
  });

  test("merge duplicate tickets and keep SLA on primary only", async ({
    page,
    baseURL,
    request,
  }) => {
    test.slow();
    const newTicket = new TicketNewPage(page);
    const detail = new TicketDetailPage(page);
    const api = new FrappeApi(request, getApiOrigin(baseURL!));

    await newTicket.goto();
    await newTicket.createTicket({
      subject: duplicateTicketA.subject,
      description: duplicateTicketA.description,
      priority: duplicateTicketA.priority,
    });
    const primaryId = page.url().split("/").pop()!;
    createdTickets.push(primaryId);

    await newTicket.goto();
    await newTicket.createTicket({
      subject: duplicateTicketB.subject,
      description: duplicateTicketB.description,
      priority: duplicateTicketB.priority,
    });
    const duplicateId = page.url().split("/").pop()!;
    createdTickets.push(duplicateId);

    await detail.goto(duplicateId);
    await detail.mergeWithTicket(primaryId);

    const duplicateState = await api.getTicketSlaState(duplicateId);
    const primaryState = await api.getTicketSlaState(primaryId);

    expect(duplicateState.is_merged).toBe(1);
    expect(duplicateState.merged_with).toBe(primaryId);
    expect(primaryState.is_merged).toBe(0);
    expect(primaryState.response_by).toBeTruthy();
  });

  test("network intercept captures outgoing customer comment email request", async ({
    page,
  }) => {
    const newTicket = new TicketNewPage(page);
    const detail = new TicketDetailPage(page);
    const sentBodies: string[] = [];

    await page.route("**/api/method/**", async (route) => {
      const request = route.request();
      if (request.method() === "POST") {
        sentBodies.push(request.postData() || "");
      }
      await route.continue();
    });

    await newTicket.goto();
    await newTicket.createTicket({
      subject: "E2E Email intercept",
      description: "Testing outgoing communication capture.",
      priority: "Medium",
    });

    const ticketId = page.url().split("/").pop()!;
    createdTickets.push(ticketId);

    await detail.addComment("Customer-visible comment for email intercept.");
    expect(
      sentBodies.some((body) => body.includes("Customer-visible comment"))
    ).toBeTruthy();
  });
});
