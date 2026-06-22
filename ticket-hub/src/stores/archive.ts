import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useProjectsStore } from "./projects";
import { useWorkspaceStore } from "./workspace";

export interface ArchivedOrgRow {
  name: string;
  organization_name: string;
  slug?: string;
  modified?: string;
}

export interface ArchivedProjectRow {
  name: string;
  project_name: string;
  cc_organization: string;
  modified?: string;
}

export const useArchiveStore = defineStore("archive", () => {
  const organizations = ref<ArchivedOrgRow[]>([]);
  const projects = ref<ArchivedProjectRow[]>([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function fetchOrganizations() {
    loading.value = true;
    error.value = null;
    try {
      organizations.value = await frappeCall<ArchivedOrgRow[]>(
        "helpdesk.api.tenant.list_archived_organizations"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load archived organisations";
      organizations.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchProjects(organization?: string) {
    loading.value = true;
    error.value = null;
    try {
      projects.value = await frappeCall<ArchivedProjectRow[]>(
        "helpdesk.api.tenant.list_archived_projects",
        { organization: organization || undefined }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load archived projects";
      projects.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function restoreOrganization(name: string) {
    await frappeCall("helpdesk.api.tenant.restore_organization", { organization: name });
    await fetchOrganizations();
    await useWorkspaceStore().fetchContext();
  }

  async function permanentlyDeleteOrganization(name: string) {
    await frappeCall("helpdesk.api.tenant.permanently_delete_organization", {
      organization: name,
    });
    await fetchOrganizations();
    await useWorkspaceStore().fetchContext();
  }

  async function restoreProject(name: string) {
    await frappeCall("helpdesk.api.tenant.restore_project", { project: name });
    const ws = useWorkspaceStore();
    await fetchProjects(ws.activeOrganization || undefined);
    await useProjectsStore().fetch(undefined, true);
  }

  async function permanentlyDeleteProject(name: string) {
    await frappeCall("helpdesk.api.tenant.delete_project", { project: name });
    const ws = useWorkspaceStore();
    await fetchProjects(ws.activeOrganization || undefined);
  }

  return {
    organizations,
    projects,
    loading,
    error,
    fetchOrganizations,
    fetchProjects,
    restoreOrganization,
    permanentlyDeleteOrganization,
    restoreProject,
    permanentlyDeleteProject,
  };
});
