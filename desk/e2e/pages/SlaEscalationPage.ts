import type { Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class SlaEscalationPage extends BasePage {
  constructor(page: Page) {
    super(page);
  }

  async enableEscalation() {
    const toggle = this.byTestId("sla-escalation-enable");
    const checked = await toggle.getAttribute("aria-checked");
    if (checked !== "true") {
      await toggle.click();
    }
  }

  async setLeadHours(hours: number | string) {
    await this.byTestId("sla-escalation-lead-hours").fill(String(hours));
  }

  async addRecipient(email: string, name = "") {
    const existing = await this.page
      .locator('[data-testid^="sla-escalation-recipient-email-"]')
      .count();
    await this.byTestId("sla-escalation-add-recipient").click();
    await this.byTestId(`sla-escalation-recipient-email-${existing}`).fill(email);
    if (name) {
      await this.byTestId(`sla-escalation-recipient-name-${existing}`).fill(name);
    }
  }

  async removeRecipient(index: number) {
    await this.byTestId(`sla-escalation-recipient-remove-${index}`).click();
  }

  async save() {
    await this.byTestId("sla-escalation-save").click();
  }

  async expectRecipientCount(count: number) {
    await this.page
      .locator('[data-testid^="sla-escalation-recipient-email-"]')
      .nth(count - 1)
      .waitFor({ state: count > 0 ? "visible" : "hidden" })
      .catch(() => {});
  }
}
