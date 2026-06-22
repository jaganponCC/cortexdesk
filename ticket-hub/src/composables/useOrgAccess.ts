import { computed } from "vue";
import { useWorkspaceStore } from "@/stores/workspace";

/** Mirrors desk `useOrgAdminAccess` using workspace context roles. */
export function useOrgAccess() {
  const ws = useWorkspaceStore();

  const isAdmin = computed(
    () =>
      !!ws.context?.is_global_administrator ||
      !!ws.context?.roles?.includes("System Manager") ||
      !!ws.context?.roles?.includes("Administrator")
  );

  const isManager = computed(() => !!ws.context?.roles?.includes("Agent Manager"));

  const isSuperAdmin = computed(() => !!ws.context?.is_super_admin);

  const canManageTicketStatuses = computed(
    () => !!ws.context?.can_manage_ticket_statuses || isSuperAdmin.value
  );

  const canManageTicketFormFields = computed(
    () => !!ws.context?.can_manage_ticket_form_fields || isSuperAdmin.value
  );

  const canOpenSettings = computed(
    () =>
      isSuperAdmin.value ||
      isAdmin.value ||
      isManager.value ||
      !!ws.context?.is_platform_admin ||
      !!ws.context?.can_manage_members
  );

  const canManageMembers = computed(
    () =>
      !!ws.context?.can_manage_members ||
      !!ws.context?.is_platform_admin ||
      !!ws.context?.is_global_administrator ||
      isAdmin.value ||
      isManager.value
  );

  const canManageProjects = computed(
    () => !!ws.context?.can_manage_projects
  );

  const showWorkspaceNav = computed(
    () => !!ws.context?.is_platform_admin && !ws.context?.can_access_organisations_nav
  );

  const showOrganisationsNav = computed(() => !!ws.context?.can_access_organisations_nav);

  const canAccessWorkspacePage = computed(
    () => showOrganisationsNav.value || showWorkspaceNav.value
  );

  const canAccessArchive = computed(
    () => canAccessWorkspacePage.value || canManageProjects.value
  );

  const canManageKnowledgeBase = computed(
    () =>
      isAdmin.value ||
      isManager.value ||
      !!ws.context?.is_platform_admin ||
      !!ws.context?.can_manage_members
  );

  return {
    isAdmin,
    isManager,
    isSuperAdmin,
    canManageTicketStatuses,
    canManageTicketFormFields,
    canManageKnowledgeBase,
    canOpenSettings,
    canManageMembers,
    canManageProjects,
    showWorkspaceNav,
    showOrganisationsNav,
    canAccessWorkspacePage,
    canAccessArchive,
  };
}
