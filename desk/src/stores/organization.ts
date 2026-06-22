import { useAuthStore } from "@/stores/auth";
import { createResource } from "frappe-ui";
import { defineStore } from "pinia";
import { computed } from "vue";

export interface OrganizationRow {
  name: string;
  organization_name: string;
  slug: string;
  email_domains?: string;
}

function applyCsrfToken(data?: { csrf_token?: string }) {
  const token = data?.csrf_token;
  if (token && token !== "{{ csrf_token }}") {
    window.csrf_token = token;
  }
}

export const useOrganizationStore = defineStore("organization", () => {
  const workspace = createResource({
    url: "helpdesk.api.tenant.get_workspace_context",
    auto: true,
    onSuccess(data) {
      applyCsrfToken(data);
    },
  });

  const sessionOrganization = computed(
    () => workspace.data?.session_organization as string | undefined
  );
  const activeOrganization = computed(
    () =>
      (workspace.data?.session_organization ||
        workspace.data?.active_organization) as string | undefined
  );
  const isGlobalAdministrator = computed(
    () => !!workspace.data?.is_global_administrator
  );
  const activeOrganizationLabel = computed(() => {
    const id = activeOrganization.value;
    if (!id) return "";
    const row = (workspace.data?.organizations as OrganizationRow[] | undefined)?.find(
      (o) => o.name === id
    );
    return row?.organization_name || id;
  });
  const isPlatformAdmin = computed(() => !!workspace.data?.is_platform_admin);
  const isInWorkspace = computed(() => !!workspace.data?.is_in_workspace);
  const organizations = computed(
    () => (workspace.data?.organizations as OrganizationRow[]) || []
  );
  const switchableOrganizationCount = computed(
    () => (workspace.data?.switchable_organization_count as number) || 0
  );
  const cortexcraftOrganization = computed(
    () => workspace.data?.cortexcraft_organization as string | undefined
  );
  const tenancyReady = computed(() => !!workspace.data?.tenancy_ready);

  const switchableOrganizations = createResource({
    url: "helpdesk.api.tenant.list_switchable_organizations",
    auto: false,
  });

  const switchOrganization = createResource({
    url: "helpdesk.api.tenant.switch_organization",
    auto: false,
    onSuccess(data) {
      applyCsrfToken(data);
      workspace.reload();
    },
  });

  function enterOrganization(organization: string) {
    return switchOrganization.submit({ organization });
  }

  function scopedOrganizationFilter() {
    if (!tenancyReady.value) {
      return {};
    }
    const org = activeOrganization.value;
    if (org) {
      return { cc_organization: ["=", org] };
    }
    if (isGlobalAdministrator.value && cortexcraftOrganization.value) {
      return { cc_organization: ["=", cortexcraftOrganization.value] };
    }
    return { cc_organization: ["in", []] };
  }

  const ticketListFilter = computed(() => scopedOrganizationFilter());

  const notificationListFilter = computed(() => scopedOrganizationFilter());

  const contactListFilter = computed(() => scopedOrganizationFilter());

  /** Sidebar /organisations + logo admin menu — Frappe user Administrator only. */
  const canAccessOrganisationsNav = computed(() => {
    const ws = workspace.data;
    if (ws) {
      return !!(
        ws.can_access_organisations_nav || ws.is_global_administrator
      );
    }
    return useAuthStore().canAccessOrganisationsNav;
  });

  return {
    workspace,
    sessionOrganization,
    activeOrganization,
    activeOrganizationLabel,
    isGlobalAdministrator,
    canAccessOrganisationsNav,
    isPlatformAdmin,
    isInWorkspace,
    organizations,
    switchableOrganizationCount,
    switchableOrganizations,
    tenancyReady,
    enterOrganization,
    ticketListFilter,
    notificationListFilter,
    contactListFilter,
    switchOrganization,
  };
});
