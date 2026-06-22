import type { APIRequestContext } from "@playwright/test";
import { callMethod } from "./frappe-api";
import { uniqueSuffix } from "./test-data";
import {
  ensureWorkspace,
  getWorkspaceContext,
  type WorkspaceContext,
} from "./workspace";

const FIRE_CONTROL_PATTERN = /fire\s*control/i;

export function getE2ESiteOrigin(): string {
  return (
    process.env.E2E_SITE_ORIGIN ||
    (process.env.E2E_BASE_URL || "http://cortexdesk.localhost:8000/ticket_hub/").replace(
      /\/ticket_hub\/?$/,
      ""
    )
  );
}

/** Map main site origin to `{slug}.cortexdesk.{localhost|cortexcraft.com}`. */
export function orgWorkspaceOrigin(slug: string | undefined, siteOrigin = getE2ESiteOrigin()): string {
  if (!slug) return siteOrigin;
  const url = new URL(siteOrigin);
  const host = url.hostname.toLowerCase();

  if (host.endsWith(".localhost")) {
    url.hostname = `${slug}.cortexdesk.localhost`;
    return url.origin;
  }
  if (host.endsWith(".cortexcraft.com")) {
    url.hostname = `${slug}.cortexdesk.cortexcraft.com`;
    return url.origin;
  }
  if (host === "helpdesk.localhost" || host === "cortexdesk.localhost") {
    url.hostname = `${slug}.cortexdesk.localhost`;
    return url.origin;
  }
  if (host === "tickets.cortexcraft.com" || host === "cortexdesk.cortexcraft.com") {
    url.hostname = `${slug}.cortexdesk.cortexcraft.com`;
    return url.origin;
  }

  return siteOrigin.replace("://helpdesk.", `://${slug}.cortexdesk.`);
}

export function isFireControlOrganization(org: {
  name?: string;
  organization_name?: string;
}): boolean {
  const label = `${org.organization_name || ""} ${org.name || ""}`;
  return FIRE_CONTROL_PATTERN.test(label);
}

/** Pick a workspace that is not Fire Control (never mutate Fire Control in E2E). */
export function pickNonFireControlOrg(
  ctx: WorkspaceContext
): { name: string; organization_name: string; slug?: string } | undefined {
  const orgs = (ctx.organizations || []).filter((org) => !isFireControlOrganization(org));
  return (
    orgs.find((org) => /cortexcraft/i.test(`${org.organization_name || ""} ${org.name || ""}`)) ||
    orgs.find((org) => !/archive/i.test(org.organization_name || "")) ||
    orgs[0]
  );
}

export function orgTicketHubUrl(slug: string | undefined, path = ""): string {
  const origin = orgWorkspaceOrigin(slug);
  const normalized = path.replace(/^\//, "");
  return `${origin}/ticket_hub/${normalized}`;
}

export async function ensureNonFireControlWorkspace(
  request: APIRequestContext,
  origin: string
): Promise<WorkspaceContext & { test_organization: string; test_organization_slug: string }> {
  let ctx = await getWorkspaceContext(request, origin);
  const existing = pickNonFireControlOrg(ctx);

  if (existing) {
    ctx = await ensureWorkspace(request, origin, { organization: existing.name });
    return {
      ...ctx,
      test_organization: existing.name,
      test_organization_slug: existing.slug || "",
    };
  }

  const suffix = uniqueSuffix().replace(/[^a-z0-9-]/gi, "").slice(0, 24).toLowerCase();
  const organizationName = `E2E Test Org ${suffix}`;
  const slug = `e2e-${suffix}`.slice(0, 40);

  await callMethod(request, origin, "helpdesk.api.tenant.create_organization", {
    organization_name: organizationName,
    slug,
    profile: {
      invoicing_contact_phone: "+64 21 000 0001",
    },
  });

  ctx = await getWorkspaceContext(request, origin);
  const createdOrg =
    ctx.organizations.find((o) => o.organization_name === organizationName) ||
    ctx.organizations.find((o) => o.name === slug);
  const orgId = createdOrg?.name || slug;
  ctx = await ensureWorkspace(request, origin, { organization: orgId });

  return {
    ...ctx,
    test_organization: orgId,
    test_organization_slug: createdOrg?.slug || slug,
  };
}

export async function createTestProject(
  request: APIRequestContext,
  origin: string,
  organization: string,
  projectName: string,
  description = "E2E smoke project"
) {
  return callMethod(request, origin, "helpdesk.api.tenant.create_project", {
    organization,
    project_name: projectName,
    description,
  });
}

export async function archiveTestProject(
  request: APIRequestContext,
  origin: string,
  projectName: string
) {
  return callMethod(request, origin, "helpdesk.api.tenant.archive_project", {
    project: projectName,
  });
}
