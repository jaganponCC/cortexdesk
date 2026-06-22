import { test, expect } from "@playwright/test";
import { callMethod } from "../helpers/frappe-api";

test.describe("Settings API contracts", () => {
  const origin = process.env.E2E_SITE_ORIGIN || "http://cortexdesk.localhost:8000";

  test("email notification GET loader", async ({ playwright }) => {
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const data = await callMethod(
      request,
      origin,
      "helpdesk.api.settings.email_notifications.get_data",
      { notification: "acknowledgement" },
      "GET"
    );
    expect(data).toHaveProperty("enabled");
    expect(data).toHaveProperty("content");
    await request.dispose();
  });

  test("SLA escalation settings round-trip shape", async ({ playwright }) => {
    const request = await playwright.request.newContext({
      storageState: "e2e/.auth/agent.json",
    });
    const data = await callMethod(
      request,
      origin,
      "helpdesk.api.settings.sla_escalation.get_settings"
    );
    expect(data).toHaveProperty("enable_sla_escalation");
    expect(data).toHaveProperty("sla_escalation_lead_time_minutes");
    expect(Array.isArray(data.recipients)).toBe(true);
    await request.dispose();
  });
});
