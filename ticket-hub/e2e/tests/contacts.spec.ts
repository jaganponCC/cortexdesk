import { test } from "@playwright/test";
import { ContactsPage } from "../pages/ContactsPage";
import { testEmail, uniqueSuffix } from "../helpers/test-data";

test.describe("Contacts", () => {
  test("creates a contact via UI", async ({ page }) => {
    const contacts = new ContactsPage(page);
    const email = testEmail("e2e-contact");
    await contacts.goto();
    await contacts.createContact({
      firstName: `E2E Contact ${uniqueSuffix()}`,
      email,
      mobile: "555-0100",
    });
    await page.getByText(email).waitFor({ state: "visible" });
  });
});
