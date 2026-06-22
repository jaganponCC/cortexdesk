import type { Locator, Page } from "@playwright/test";

async function resolveSelectField(root: Locator, label: string | RegExp) {
  const byRole = root.getByRole("combobox", { name: label });
  if ((await byRole.count()) > 0) {
    return byRole.first().locator("xpath=ancestor::div[contains(@class,'v-field')]");
  }

  const byLabel = root.getByLabel(label);
  if ((await byLabel.count()) > 0) {
    return byLabel.first().locator("xpath=ancestor::div[contains(@class,'v-field')]");
  }

  return root.locator(".v-field").filter({
    has: root.locator("label.v-label, .v-label").filter({ hasText: label }),
  }).first();
}

async function openVuetifySelect(root: Locator, label: string | RegExp) {
  const field = await resolveSelectField(root, label);
  await field.locator(".v-field__append-inner, .v-field__field").first().click();
}

async function pickFromOpenSelect(page: Page, index: number, option?: string | RegExp) {
  const overlayMenu = page.locator(".v-overlay--active.v-menu").last();
  const listbox = page.locator('[role="listbox"]:visible').last();

  if (await overlayMenu.isVisible().catch(() => false)) {
    const items = overlayMenu.locator(".v-list-item, [role='option']");
    if (option) {
      await items.filter({ hasText: option }).first().click();
    } else {
      await items.nth(index).click();
    }
    return;
  }

  if (await listbox.isVisible().catch(() => false)) {
    const items = listbox.locator("[role='option'], .v-list-item");
    if (option) {
      await items.filter({ hasText: option }).first().click();
    } else {
      await items.nth(index).click();
    }
    return;
  }

  throw new Error("No open Vuetify select menu or listbox found");
}

export async function closeVuetifyMenus(page: Page) {
  await page.keyboard.press("Escape");
  await page
    .locator(".v-overlay--active.v-menu")
    .waitFor({ state: "hidden", timeout: 3000 })
    .catch(() => undefined);
  await page
    .locator('[role="listbox"]:visible')
    .waitFor({ state: "hidden", timeout: 3000 })
    .catch(() => undefined);
}

/** Open a Vuetify v-select by field label and pick an option. */
export async function pickVuetifySelect(
  page: Page,
  label: string | RegExp,
  option?: string | RegExp,
  container?: Locator
) {
  const root = container || page.locator("body");
  await openVuetifySelect(root, label);
  await pickFromOpenSelect(page, 0, option);
  await closeVuetifyMenus(page);
}

/** Pick the Nth option (0-based) from a Vuetify v-select. */
export async function pickVuetifySelectNth(
  page: Page,
  label: string | RegExp,
  index: number,
  container?: Locator
) {
  const root = container || page.locator("body");
  await closeVuetifyMenus(page);
  await openVuetifySelect(root, label);
  await pickFromOpenSelect(page, index);
  await closeVuetifyMenus(page);
}

/** Type into the first TipTap / ProseMirror editor on the page. */
export async function fillRichText(page: Page, text: string, index = 0) {
  const editor = page.locator(".ProseMirror").nth(index);
  await editor.click();
  await editor.fill(text);
}
