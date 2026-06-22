import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { frappeCall, getBoot } from "@/api/frappe";
import type { OrganizationProfile } from "@/stores/organizationProfile";

export interface WorkspaceOrg {
  name: string;
  organization_name: string;
  slug?: string;
  logo?: string;
  is_admin_org?: boolean;
}

export interface WorkspaceContext {
  active_organization: string | null;
  session_organization: string | null;
  tenancy_ready: boolean;
  organizations: WorkspaceOrg[];
  member_organizations: string[];
  is_platform_admin: boolean;
  is_global_administrator: boolean;
  is_super_admin?: boolean;
  can_access_organisations_nav: boolean;
  is_in_workspace: boolean;
  cortexcraft_organization?: string;
  workspace_host?: {
    scoped?: boolean;
    slug?: string;
    organization_name?: string;
    logo?: string;
  } | null;
  workspace_branding?: {
    name?: string;
    organization_name?: string;
    slug?: string;
    logo?: string;
    login_accent_color?: string;
  } | null;
  roles?: string[];
  can_manage_ticket_statuses?: boolean;
  can_manage_ticket_form_fields?: boolean;
  can_manage_projects?: boolean;
  can_manage_members?: boolean;
  can_view_org_wide_dashboard?: boolean;
  workspace_host_denied?: boolean;
  workspace_host_organization_name?: string | null;
  projects?: { name: string; project_name?: string; cc_organization?: string }[];
}

export const useWorkspaceStore = defineStore("workspace", () => {
  const context = ref<WorkspaceContext | null>(null);
  const switchableOrgs = ref<WorkspaceOrg[]>([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  const activeOrganization = computed(() => context.value?.active_organization || null);
  const activeOrganizationLabel = computed(() => {
    const branding = context.value?.workspace_branding;
    if (branding?.organization_name) return branding.organization_name;
    const host = context.value?.workspace_host;
    if (host?.organization_name) return host.organization_name;
    const id = activeOrganization.value;
    if (!id) return "";
    const org = context.value?.organizations?.find((o) => o.name === id);
    return org?.organization_name || id;
  });
  const isInWorkspace = computed(() => !!context.value?.is_in_workspace);
  const canManageOrg = computed(
    () =>
      !!context.value?.is_platform_admin ||
      !!context.value?.is_global_administrator
  );
  const canAccessOrganisationsNav = computed(
    () => !!context.value?.can_access_organisations_nav
  );
  const canCreateTicket = computed(
    () => !!context.value?.is_in_workspace && (context.value?.projects?.length ?? 0) > 0
  );

  async function fetchContext() {
    loading.value = true;
    error.value = null;
    try {
      context.value = await frappeCall<WorkspaceContext>(
        "helpdesk.api.tenant.get_workspace_context"
      );
      const bootHost = getBoot().workspace_host;
      if (
        bootHost?.scoped &&
        !bootHost.not_found &&
        bootHost.organization &&
        context.value?.active_organization !== bootHost.organization
      ) {
        context.value = await frappeCall<WorkspaceContext>(
          "helpdesk.api.tenant.get_workspace_context"
        );
      }
      if (context.value?.can_access_organisations_nav) {
        switchableOrgs.value = await frappeCall<WorkspaceOrg[]>(
          "helpdesk.api.tenant.list_switchable_organizations"
        );
      } else {
        switchableOrgs.value = context.value?.organizations || [];
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load workspace";
    } finally {
      loading.value = false;
    }
  }

  async function enterWorkspace(organization: string) {
    context.value = await frappeCall<WorkspaceContext>(
      "helpdesk.api.tenant.switch_organization",
      { organization }
    );
    switchableOrgs.value = context.value?.organizations || switchableOrgs.value;
  }

  async function leaveWorkspace() {
    context.value = await frappeCall<WorkspaceContext>(
      "helpdesk.api.tenant.switch_organization",
      { organization: null }
    );
  }

  async function createOrganization(
    organization_name: string,
    slug: string,
    profile: Partial<OrganizationProfile> = {}
  ) {
    await frappeCall("helpdesk.api.tenant.create_organization", {
      organization_name,
      slug,
      profile,
    });
    await fetchContext();
  }

  async function archiveOrganization(organization: string) {
    const result = await frappeCall<{ context?: WorkspaceContext }>(
      "helpdesk.api.tenant.archive_organization",
      { organization }
    );
    if (result?.context) context.value = result.context;
    await fetchContext();
  }

  async function permanentlyDeleteOrganization(organization: string) {
    const result = await frappeCall<{ context?: WorkspaceContext }>(
      "helpdesk.api.tenant.permanently_delete_organization",
      { organization }
    );
    if (result?.context) context.value = result.context;
    await fetchContext();
  }

  return {
    context,
    switchableOrgs,
    loading,
    error,
    activeOrganization,
    activeOrganizationLabel,
    isInWorkspace,
    canManageOrg,
    canAccessOrganisationsNav,
    canCreateTicket,
    fetchContext,
    enterWorkspace,
    leaveWorkspace,
    createOrganization,
    archiveOrganization,
    permanentlyDeleteOrganization,
  };
});
