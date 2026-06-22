import type { Locator, Page } from "@playwright/test";
import { closeVuetifyMenus, pickVuetifySelect } from "../helpers/vuetify";

async function pickCountryCode(page: Page, dialCode: string, container: Locator) {
  const combo = container.getByRole("combobox", { name: /country code/i });
  await combo.click();
  await page
    .locator(".v-overlay--active")
    .getByText(dialCode, { exact: false })
    .first()
    .click();
  await closeVuetifyMenus(page);
}

export class MembersPage {
  constructor(private readonly page: Page) {}

  async goto() {
    await this.page.goto("members");
    await this.page.getByRole("main").getByRole("heading", { name: /members/i }).waitFor();
  }

  async expectCanManage() {
    await this.page.getByRole("button", { name: /create user/i }).waitFor({ state: "visible" });
  }

  async openCreateDialog() {
    await this.page.getByRole("button", { name: /create user/i }).click();
    const dialog = this.page.getByRole("dialog");
    await dialog.waitFor();
    await dialog.getByLabel(/^email$/i).waitFor();
  }

  private createDialog() {
    return this.page.getByRole("dialog").filter({ has: this.page.getByLabel(/^email$/i) });
  }

  async createUser(input: {
    email: string;
    firstName: string;
    role?: string;
    password?: string;
    phoneCountryCode?: string;
    phoneNumber?: string;
    phoneExtension?: string;
  }) {
    await this.openCreateDialog();
    const dialog = this.createDialog();
    await dialog.getByLabel(/^email$/i).fill(input.email);
    await dialog.getByLabel(/first name/i).fill(input.firstName);

    if (input.password) {
      await dialog.getByLabel(/^password$/i).fill(input.password);
    }
    if (input.role) {
      await pickVuetifySelect(this.page, /^role$/i, input.role, dialog);
    }
    if (input.phoneCountryCode) {
      await pickCountryCode(this.page, input.phoneCountryCode, dialog);
    }
    if (input.phoneNumber) {
      await dialog.getByLabel(/^number$/i).fill(input.phoneNumber);
    }
    if (input.phoneExtension) {
      await dialog.getByLabel(/^ext\.?$/i).fill(input.phoneExtension);
    }

    await dialog.getByRole("button", { name: /create user/i }).click();
    await this.page
      .locator("tr")
      .filter({ hasText: input.email })
      .first()
      .waitFor({ state: "visible", timeout: 30_000 });
  }

  async expectUserInTable(email: string) {
    await this.page.locator("tr").filter({ hasText: email }).waitFor({ state: "visible" });
  }

  async removeUser(email: string) {
    const row = this.page.locator("tr").filter({ hasText: email }).first();
    await row.getByRole("button", { name: /remove member/i }).click();
    const dialog = this.page.getByRole("dialog").filter({ hasText: /remove member/i });
    await dialog.getByText(/are you sure you want to remove/i).waitFor();
    await dialog.getByRole("button", { name: /^remove$/i }).click();
    await row.waitFor({ state: "hidden", timeout: 30_000 });
  }

  async openPasswordReset(email: string) {
    const row = this.page.locator("tr").filter({ hasText: email }).first();
    await row.getByRole("button", { name: /reset password/i }).click();
    await this.page.getByText(/reset password/i).waitFor();
  }

  async savePasswordReset(newPassword: string) {
    await this.page.getByLabel(/new password/i).fill(newPassword);
    await this.page.getByRole("button", { name: /^save$/i }).click();
  }
}
