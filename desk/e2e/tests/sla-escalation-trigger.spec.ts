import { test, expect } from "@playwright/test";
import { FrappeApi, getApiOrigin } from "../helpers/frappe-api";
import { MailpitClient } from "../helpers/mailpit";
import { fixedClockBase, isoAtOffset } from "../helpers/time";
import {
  defaultSlaEscalationSettings,
  immediateEscalationSettings,
} from "../fixtures/sla-settings";

test.describe("SLA escalation time trigger", () => {
  let settingsSnapshot: unknown;
  const createdTickets: string[] = [];

  test.beforeEach(async ({ baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    settingsSnapshot = await api.snapshotSlaSettings();
    await api.updateSlaEscalationSettings({
      enable_sla_escalation: 1,
      sla_escalation_lead_time_minutes:
        defaultSlaEscalationSettings.sla_escalation_lead_time_minutes,
      recipients: [...defaultSlaEscalationSettings.recipients],
    });
  });

  test.afterEach(async ({ baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    for (const ticketName of createdTickets.splice(0)) {
      await api.cleanupTicket(ticketName).catch(() => {});
    }
    await api.restoreSlaSettings(settingsSnapshot);
  });

  test("does not escalate before lead window; escalates when threshold crossed", async ({
    baseURL,
    request,
  }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    const base = fixedClockBase();

    // Deadline T0+180m, lead 120m => escalate when now >= T0+60m
    const seeded = await api.seedEscalationTicket({
      subject: "E2E SLA threshold",
      deadline_minutes_from_now: 180,
      base_now: isoAtOffset(base, 0),
    });
    createdTickets.push(seeded.name);

    await api.runSlaEscalationJob(isoAtOffset(base, 50));
    let state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(0);

    await api.runSlaEscalationJob(isoAtOffset(base, 65));
    state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(1);
    expect(state.sla_escalation_sent_on).toBeTruthy();

    const queue = await api.countQueuedEmails(seeded.name, "SLA");
    expect(queue.count).toBeGreaterThan(0);
  });

  test("immediate escalation when SLA window is smaller than lead buffer", async ({
    baseURL,
    request,
  }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    await api.updateSlaEscalationSettings({
      enable_sla_escalation: 1,
      sla_escalation_lead_time_minutes:
        immediateEscalationSettings.sla_escalation_lead_time_minutes,
      recipients: [...immediateEscalationSettings.recipients],
    });

    const base = fixedClockBase();
    const seeded = await api.seedEscalationTicket({
      subject: "E2E SLA immediate",
      deadline_minutes_from_now: 60,
      base_now: isoAtOffset(base, 0),
    });
    createdTickets.push(seeded.name);

    await api.runSlaEscalationJob(isoAtOffset(base, 0));
    const state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(1);
  });

  test("zero-hour buffer fires exactly at deadline boundary", async ({
    baseURL,
    request,
  }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    await api.updateSlaEscalationSettings({
      enable_sla_escalation: 1,
      sla_escalation_lead_time_minutes: 0,
      recipients: [{ email: "authority.zero@example.com", recipient_name: "Zero" }],
    });

    const base = fixedClockBase();
    const seeded = await api.seedEscalationTicket({
      subject: "E2E SLA zero buffer",
      deadline_minutes_from_now: 120,
      base_now: isoAtOffset(base, 0),
    });
    createdTickets.push(seeded.name);

    await api.runSlaEscalationJob(isoAtOffset(base, 119));
    let state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(0);

    await api.runSlaEscalationJob(isoAtOffset(base, 120));
    state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(1);
  });

  test("addressed ticket does not escalate right before buffer threshold", async ({
    baseURL,
    request,
  }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    const base = fixedClockBase();

    const seeded = await api.seedEscalationTicket({
      subject: "E2E SLA addressed",
      deadline_minutes_from_now: 180,
      base_now: isoAtOffset(base, 0),
    });
    createdTickets.push(seeded.name);

    await api.markTicketAddressed(seeded.name);
    await api.runSlaEscalationJob(isoAtOffset(base, 65));

    const state = await api.getTicketSlaState(seeded.name);
    expect(state.sla_escalation_email_sent).toBe(0);

    const queue = await api.countQueuedEmails(seeded.name, "SLA");
    expect(queue.count).toBe(0);
  });

  test("browser clock mock keeps lead-hours input stable across timezone offsets", async ({
    page,
    baseURL,
  }) => {
    const settingsModal = await import("../pages/SettingsModalPage");
    const slaPage = await import("../pages/SlaEscalationPage");

    const modal = new settingsModal.SettingsModalPage(page);
    const escalation = new slaPage.SlaEscalationPage(page);

    await page.clock.install({ time: fixedClockBase() });
    await page.goto("/");
    await modal.openViaShortcut();
    await modal.openSlaEscalationTab();
    await escalation.enableEscalation();
    await escalation.setLeadHours(2);

    const leadInput = page.getByTestId("sla-escalation-lead-hours");
    await expect(leadInput).toHaveValue("2");
    await expect(page.getByText(/120 minutes/i)).toBeVisible();

    await page.clock.fastForward("01:05:00");
    await expect(leadInput).toHaveValue("2");
  });

  test("optional Mailpit verifies authority email delivery", async ({
    baseURL,
    request,
  }) => {
    test.skip(!process.env.E2E_MAILPIT_URL, "Mailpit URL not configured");

    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    const mailpit = new MailpitClient(request, process.env.E2E_MAILPIT_URL!);
    await mailpit.deleteAll();

    const base = fixedClockBase();
    const seeded = await api.seedEscalationTicket({
      subject: "E2E SLA Mailpit",
      deadline_minutes_from_now: 60,
      base_now: isoAtOffset(base, 0),
    });
    createdTickets.push(seeded.name);

    await api.runSlaEscalationJob(isoAtOffset(base, 0));
    const message = await mailpit.waitForMessage((m) =>
      /sla|escalat/i.test(m.Subject)
    );

    expect(
      message.To.some((recipient) => recipient.Address.includes("authority"))
    ).toBeTruthy();
  });
});
