import { useAuthStore } from "@/stores/auth";
import { useOrganizationStore } from "@/stores/organization";
import { computed } from "vue";

/** Settings modal — Administrator, Agent Manager, or HD Platform Admin. */
export function useOrgAdminAccess() {
  const authStore = useAuthStore();
  const orgStore = useOrganizationStore();

  const canManageMembers = computed(
    () =>
      orgStore.isInWorkspace &&
      !!orgStore.workspace.data?.can_manage_members
  );

  const canOpenSettings = computed(
    () =>
      authStore.isAdmin ||
      authStore.isManager ||
      authStore.isPlatformAdmin ||
      !!orgStore.workspace.data?.can_manage_members
  );

  const canAccessMembersRoute = computed(() => canManageMembers.value);

  const canAccessWorkspacePage = computed(
    () => orgStore.canAccessOrganisationsNav || orgStore.isPlatformAdmin
  );

  const canCreateOrganisation = computed(
    () => orgStore.canAccessOrganisationsNav
  );

  return {
    canOpenSettings,
    canManageMembers,
    canAccessMembersRoute,
    canAccessWorkspacePage,
    canCreateOrganisation,
  };
}
