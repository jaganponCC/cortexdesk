import type { APIRequestContext } from "@playwright/test";
import { callMethod } from "./frappe-api";

export interface WorkspaceContext {
  active_organization: string | null;
  is_in_workspace: boolean;
  organizations: { name: string; organization_name: string }[];
  member_organizations?: string[];
  cortexcraft_organization?: string;
  can_create_ticket?: boolean;
  is_platform_admin?: boolean;
  is_global_administrator?: boolean;
  can_access_organisations_nav?: boolean;
  can_manage_members?: boolean;
  can_manage_projects?: boolean;
}

export interface EnsureWorkspaceOptions {
  organization?: string;
  preferMemberOrg?: boolean;
}

export async function getWorkspaceContext(
  request: APIRequestContext,
  origin: string
): Promise<WorkspaceContext> {
  return callMethod(request, origin, "helpdesk.api.tenant.get_workspace_context");
}

/** Ensure the authenticated user has an active workspace session. */
export async function ensureWorkspace(
  request: APIRequestContext,
  origin: string,
  options: EnsureWorkspaceOptions = {}
): Promise<WorkspaceContext> {
  let ctx = await getWorkspaceContext(request, origin);
  if (ctx.is_in_workspace) return ctx;

  let org = options.organization;
  if (!org) {
    if (options.preferMemberOrg && ctx.member_organizations?.length) {
      org = ctx.member_organizations[0];
    } else if (ctx.organizations?.length) {
      org =
        ctx.organizations.find((o) => o.organization_name)?.name || ctx.organizations[0].name;
    } else if (ctx.cortexcraft_organization) {
      org = ctx.cortexcraft_organization;
    }
  }

  if (!org) return ctx;

  ctx = await callMethod(request, origin, "helpdesk.api.tenant.switch_organization", {
    organization: org,
  });
  return ctx;
}

export function getSiteOrigin(testInfo: { project: { metadata: Record<string, unknown> } }): string {
  return testInfo.project.metadata.siteOrigin as string;
}
