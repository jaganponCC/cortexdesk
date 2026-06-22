import type { Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class SettingsModalPage extends BasePage {
  constructor(page: Page) {
    super(page);
  }

  async openViaShortcut() {
    await this.page.keyboard.press(process.platform === "darwin" ? "Meta+," : "Control+,");
    await this.byTestId("settings-nav-sla-escalation").waitFor({ state: "visible" });
  }

  async openSlaEscalationTab() {
    await this.byTestId("settings-nav-sla-escalation").click();
    await this.byTestId("sla-escalation-enable").waitFor({ state: "visible" });
  }
}
