import { test, expect } from "@playwright/test";
import { AUTH_FILES } from "../helpers/auth-paths";
import { callMethod } from "../helpers/frappe-api";
import { getSiteOrigin } from "../helpers/workspace";
import { pickVuetifySelect } from "../helpers/vuetify";
import { createTicket, getTicket } from "../helpers/ticket-hub-api";
import { testSubject, uniqueSuffix } from "../helpers/test-data";

const FIRECONTROL_ORG =
  process.env.E2E_FIRECONTROL_ORG || "Fire Control services limited";

type ProjectMember = { user: string; member_role?: string };
type AssignableRow = { user?: string; name?: string; agent_name?: string };
type ProjectRow = { name: string; project_name: string; cc_organization: string };

async function ensureFirecontrolWorkspace(
  request: import("@playwright/test").APIRequestContext,
  origin: string
) {
  await callMethod(request, origin, "helpdesk.api.tenant.switch_organization", {
    organization: FIRECONTROL_ORG,
  });
}

async function listOrgProjects(
  request: import("@playwright/test").APIRequestContext,
  origin: string
) {
  return callMethod<ProjectRow[]>(request, origin, "helpdesk.api.tenant.list_projects", {
    organization: FIRECONTROL_ORG,
  });
}

async function getProjectMembers(
  request: import("@playwright/test").APIRequestContext,
  origin: string,
  project: string
) {
  const data = await callMethod<{ members: ProjectMember[] }>(
    request,
    origin,
    "helpdesk.api.tenant.get_project",
    { project }
  );
  return (data.members || []).filter((m) => m.user);
}

async function getAssignableForProject(
  request: import("@playwright/test").APIRequestContext,
  origin: string,
  project: string
) {
  return callMethod<AssignableRow[]>(
    request,
    origin,
    "helpdesk.api.tenant.get_assignable_agents",
    {
      organization: FIRECONTROL_ORG,
      project,
    }
  );
}

function displayLabel(row: AssignableRow) {
  return row.agent_name || row.user || row.name || "";
}

async function closeOpenMenus(page: import("@playwright/test").Page) {
  await page.keyboard.press("Escape");
  await page
    .locator(".v-overlay--active.v-menu")
    .waitFor({ state: "hidden", timeout: 3000 })
    .catch(() => undefined);
}

async function openSelectOptions(page: import("@playwright/test").Page, label: RegExp) {
  const combobox = page.getByRole("combobox", { name: label }).first();
  await expect(combobox).toBeVisible({ timeout: 15_000 });
  await combobox.scrollIntoViewIfNeeded();
  const field = combobox.locator("xpath=ancestor::div[contains(@class,'v-field')]").first();
  await field.locator(".v-field__append-inner, .v-field__field").first().click();
  const overlay = page.locator(".v-overlay--active.v-menu").last();
  const listbox = page.locator('[role="listbox"]:visible').last();
  if (await overlay.isVisible().catch(() => false)) {
    return overlay.locator(".v-list-item, [role='option']");
  }
  return listbox.locator("[role='option'], .v-list-item");
}

async function expectDropdownMatchesProjectMembers(
  page: import("@playwright/test").Page,
  request: import("@playwright/test").APIRequestContext,
  origin: string,
  project: ProjectRow,
  assigneeLabel: RegExp,
  watcherLabel: RegExp
) {
  const members = await getProjectMembers(request, origin, project.name);
  const assignable = await getAssignableForProject(request, origin, project.name);
  const memberUsers = new Set(members.map((m) => m.user));
  const assignableUsers = new Set(
    assignable.map((row) => row.user || row.name).filter(Boolean)
  );
  expect(assignableUsers).toEqual(memberUsers);

  const assigneeOptions = await openSelectOptions(page, assigneeLabel);
  await expect(assigneeOptions.first()).toBeVisible({ timeout: 10_000 });
  expect(await assigneeOptions.count()).toBe(members.length);
  for (const row of assignable) {
    await expect(
      page.locator(".v-overlay--active.v-menu").last().getByText(displayLabel(row), {
        exact: false,
      })
    ).toBeVisible();
  }
  await closeOpenMenus(page);

  const watcherOptions = await openSelectOptions(page, watcherLabel);
  await expect(watcherOptions.first()).toBeVisible({ timeout: 10_000 });
  expect(await watcherOptions.count()).toBe(members.length);
  await closeOpenMenus(page);

  return { members, assignable };
}

test.describe("Project member scoping (assignee & watchers)", () => {
  test.use({ storageState: AUTH_FILES.platformAdmin });

  test.beforeEach(async ({ playwright }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });
    await ensureFirecontrolWorkspace(request, origin);
    await request.dispose();
  });

  test("API: assignable agents match all active project members per project", async ({
    playwright,
  }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });

    const projects = await listOrgProjects(request, origin);
    expect(projects.length).toBeGreaterThan(0);

    for (const project of projects) {
      const members = await getProjectMembers(request, origin, project.name);
      const assignable = await getAssignableForProject(request, origin, project.name);
      const memberUsers = new Set(members.map((m) => m.user));
      const assignableUsers = new Set(
        assignable.map((row) => row.user || row.name).filter(Boolean)
      );
      expect(
        assignableUsers,
        `Project ${project.project_name || project.name}`
      ).toEqual(memberUsers);
      expect(assignableUsers.size).toBeGreaterThan(0);
    }

    await request.dispose();
  });

  test("Test Case 1: create flow scopes assignee and watchers to selected project", async ({
    page,
    playwright,
  }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });

    const projects = await listOrgProjects(request, origin);
    const general = projects.find((p) => /general/i.test(p.project_name || p.name));
    const maintenance = projects.find((p) => /maintenance/i.test(p.project_name || p.name));
    expect(general, "General project must exist").toBeTruthy();
    expect(maintenance, "Maintenance project must exist").toBeTruthy();

    await page.goto("tickets/new");
    await expect(page.getByLabel(/^title$/i)).toBeVisible({ timeout: 15_000 });

    await pickVuetifySelect(
      page,
      /^project$/i,
      new RegExp(general!.project_name || "General", "i")
    );
    const generalResult = await expectDropdownMatchesProjectMembers(
      page,
      request,
      origin,
      general!,
      /^assignee$/i,
      /^watchers$/i
    );
    expect(generalResult.members.length).toBeGreaterThanOrEqual(2);

    await pickVuetifySelect(
      page,
      /^project$/i,
      new RegExp(maintenance!.project_name || "Maintenance", "i")
    );
    const maintenanceResult = await expectDropdownMatchesProjectMembers(
      page,
      request,
      origin,
      maintenance!,
      /^assignee$/i,
      /^watchers$/i
    );

    expect(maintenanceResult.members.length).toBeGreaterThanOrEqual(2);
    expect(maintenanceResult.members.length).toBeLessThan(generalResult.members.length);

    const generalUsers = new Set(generalResult.members.map((m) => m.user));
    const maintenanceUsers = new Set(maintenanceResult.members.map((m) => m.user));
    expect(maintenanceUsers).not.toEqual(generalUsers);

    await request.dispose();
  });

  test("Test Case 2: ticket detail project picker is editable and saveable", async ({
    page,
    playwright,
  }) => {
    const origin = getSiteOrigin(test.info());
    const request = await playwright.request.newContext({
      storageState: AUTH_FILES.platformAdmin,
    });

    const projects = await listOrgProjects(request, origin);
    expect(projects.length).toBeGreaterThanOrEqual(2);

    const general = projects.find((p) => /general/i.test(p.project_name || p.name))!;
    const maintenance =
      projects.find((p) => /maintenance/i.test(p.project_name || p.name)) ||
      projects.find((p) => p.name !== general.name)!;

    const ticketId = await createTicket(request, origin, {
      subject: testSubject(`Project edit ${uniqueSuffix()}`),
      description: "E2E project picker editability",
      cc_project: general.name,
      cc_organization: FIRECONTROL_ORG,
    });

    const editable = await callMethod<{
      can_edit_project: boolean;
      projects: { name: string; project_name: string }[];
    }>(request, origin, "helpdesk.api.tenant.get_ticket_editable_projects", {
      ticket_id: ticketId,
    });
    expect(editable.can_edit_project).toBe(true);

    await page.goto(`tickets/${ticketId}`);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible({
      timeout: 20_000,
    });

    const projectField = page.getByLabel(/^project$/i).first();
    await expect(projectField).toBeVisible({ timeout: 15_000 });
    await expect(projectField).toBeEnabled();
    await expect(projectField).not.toHaveAttribute("readonly", "");
    await expect(projectField).not.toHaveAttribute("disabled", "");

    await pickVuetifySelect(
      page,
      /^project$/i,
      new RegExp(maintenance.project_name || maintenance.name, "i")
    );

    const members = await getProjectMembers(request, origin, maintenance.name);
    const assigneeOptions = await openSelectOptions(page, /^assignee$/i);
    expect(await assigneeOptions.count()).toBe(members.length);
    await closeOpenMenus(page);

    const applyButton = page.getByRole("button", { name: /apply ticket changes|apply changes/i });
    await applyButton.scrollIntoViewIfNeeded();
    await expect(applyButton).toBeEnabled();
    await applyButton.click();
    await expect(applyButton).toBeDisabled({ timeout: 15_000 });
    await expect(page.getByText(/field not permitted|internal server error/i)).toHaveCount(
      0
    );

    await expect
      .poll(async () => {
        const updated = await getTicket(request, origin, ticketId);
        return updated.doc?.cc_project || updated.cc_project;
      })
      .toBe(maintenance.name);

    await request.dispose();
  });
});
