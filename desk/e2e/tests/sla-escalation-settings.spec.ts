import { test, expect } from "@playwright/test";
import { SettingsModalPage } from "../pages/SettingsModalPage";
import { SlaEscalationPage } from "../pages/SlaEscalationPage";
import { FrappeApi, getApiOrigin } from "../helpers/frappe-api";
import { defaultSlaEscalationSettings } from "../fixtures/sla-settings";

test.describe("SLA Escalation settings UI", () => {
  let settingsSnapshot: unknown;

  test.beforeEach(async ({ page, baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    settingsSnapshot = await api.snapshotSlaSettings();
    await page.goto("/");
    await page.waitForLoadState("networkidle");
  });

  test.afterEach(async ({ baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    await api.restoreSlaSettings(settingsSnapshot);
  });

  test("admin navigates to SLA settings and saves recipients + lead buffer", async ({
    page,
    baseURL,
    request,
  }) => {
    const settingsModal = new SettingsModalPage(page);
    const slaPage = new SlaEscalationPage(page);
    const api = new FrappeApi(request, getApiOrigin(baseURL!));

    await settingsModal.openViaShortcut();
    await settingsModal.openSlaEscalationTab();

    await slaPage.enableEscalation();
    await slaPage.setLeadHours(2);
    await slaPage.addRecipient("authority.primary@example.com", "Primary");
    await slaPage.addRecipient("authority.secondary@example.com", "Secondary");
    await slaPage.save();

    await slaPage.waitForToast(/saved/i);

    const persisted = await api.getSlaEscalationSettings();
    expect(persisted.enable_sla_escalation).toBe(true);
    expect(persisted.sla_escalation_lead_time_minutes).toBe(120);
    expect(persisted.recipients.map((r) => r.email)).toEqual(
      expect.arrayContaining([
        "authority.primary@example.com",
        "authority.secondary@example.com",
      ])
    );
  });

  test("supports add, edit, and delete authority recipient rows", async ({ page }) => {
    const settingsModal = new SettingsModalPage(page);
    const slaPage = new SlaEscalationPage(page);

    await settingsModal.openViaShortcut();
    await settingsModal.openSlaEscalationTab();
    await slaPage.enableEscalation();

    await slaPage.addRecipient("first@example.com", "First");
    await slaPage.addRecipient("second@example.com", "Second");
    await page.getByTestId("sla-escalation-recipient-email-0").fill("edited@example.com");
    await slaPage.removeRecipient(1);
    await slaPage.save();
    await slaPage.waitForToast(/saved/i);

    await expect(page.getByTestId("sla-escalation-recipient-email-0")).toHaveValue(
      "edited@example.com"
    );
    await expect(
      page.locator('[data-testid^="sla-escalation-recipient-email-"]')
    ).toHaveCount(1);
  });

  test("zero-hour buffer persists as 0 minutes", async ({ page, baseURL, request }) => {
    const settingsModal = new SettingsModalPage(page);
    const slaPage = new SlaEscalationPage(page);
    const api = new FrappeApi(request, getApiOrigin(baseURL!));

    await settingsModal.openViaShortcut();
    await settingsModal.openSlaEscalationTab();
    await slaPage.enableEscalation();
    await slaPage.setLeadHours(0);
    await slaPage.addRecipient("authority.zero@example.com");
    await slaPage.save();
    await slaPage.waitForToast(/saved/i);

    const persisted = await api.getSlaEscalationSettings();
    expect(persisted.sla_escalation_lead_time_minutes).toBe(0);
  });

  test("validation blocks save without valid recipients when enabled", async ({ page }) => {
    const settingsModal = new SettingsModalPage(page);
    const slaPage = new SlaEscalationPage(page);

    await settingsModal.openViaShortcut();
    await settingsModal.openSlaEscalationTab();
    await slaPage.enableEscalation();
    await slaPage.setLeadHours(2);
    await slaPage.save();

    await slaPage.waitForToast(/at least one valid recipient/i);
  });

  test("client-side validation blocks negative lead hours", async ({ page }) => {
    const settingsModal = new SettingsModalPage(page);
    const slaPage = new SlaEscalationPage(page);

    await settingsModal.openViaShortcut();
    await settingsModal.openSlaEscalationTab();
    await slaPage.enableEscalation();
    await slaPage.setLeadHours(-1);
    await slaPage.addRecipient("valid@example.com");
    await slaPage.save();

    await slaPage.waitForToast(/cannot be negative/i);
  });

  test("API rejects empty recipient list on enabled save", async ({ baseURL, request }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));

    await expect(
      api.updateSlaEscalationSettings({
        enable_sla_escalation: 1,
        sla_escalation_lead_time_minutes: 120,
        recipients: [],
      })
    ).rejects.toThrow(/recipient/i);
  });

  test("invalid email rows are filtered while valid rows persist", async ({
    baseURL,
    request,
  }) => {
    const api = new FrappeApi(request, getApiOrigin(baseURL!));
    const result = await api.updateSlaEscalationSettings({
      enable_sla_escalation: 1,
      sla_escalation_lead_time_minutes: defaultSlaEscalationSettings.sla_escalation_lead_time_minutes,
      recipients: [
        { email: "not-an-email", recipient_name: "Bad" },
        { email: "valid@example.com", recipient_name: "Good" },
      ],
    });

    expect(result.recipients).toHaveLength(1);
    expect(result.recipients[0].email).toBe("valid@example.com");
  });
});
