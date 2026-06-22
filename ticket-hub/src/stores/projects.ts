import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useWorkspaceStore } from "./workspace";

export interface ProjectRow {
  name: string;
  project_name: string;
  description?: string;
  cc_organization: string;
  active: number;
}

export const useProjectsStore = defineStore("projects", () => {
  const rows = ref<ProjectRow[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetch(organization?: string, includeInactive = false) {
    const ws = useWorkspaceStore();
    const org = organization || ws.activeOrganization;
    if (!org) {
      rows.value = [];
      return;
    }
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<ProjectRow[]>(
        "helpdesk.api.tenant.list_projects",
        {
          organization: org,
          include_inactive: includeInactive ? 1 : 0,
        }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load projects";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function createProject(
    project_name: string,
    description = "",
    organization?: string
  ) {
    const ws = useWorkspaceStore();
    const org = organization || ws.activeOrganization;
    if (!org) throw new Error("Select a workspace before creating projects");
    saving.value = true;
    error.value = null;
    try {
      const result = await frappeCall<{ name: string }>("helpdesk.api.tenant.create_project", {
        organization: org,
        project_name,
        description,
      });
      await fetch(org, true);
      return result?.name || "";
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to create project";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function updateProject(
    name: string,
    patch: { project_name?: string; description?: string; active?: boolean }
  ) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.update_project", {
        project: name,
        project_name: patch.project_name,
        description: patch.description,
        active: patch.active === undefined ? undefined : patch.active ? 1 : 0,
      });
      const ws = useWorkspaceStore();
      await fetch(ws.activeOrganization || undefined, true);
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to update project";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function deleteProject(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.delete_project", { project: name });
      const ws = useWorkspaceStore();
      await fetch(ws.activeOrganization || undefined, true);
      await ws.fetchContext();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not delete project";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function archiveProject(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.archive_project", { project: name });
      const ws = useWorkspaceStore();
      await fetch(ws.activeOrganization || undefined, true);
      await ws.fetchContext();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not archive project";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  return { rows, loading, saving, error, fetch, createProject, updateProject, deleteProject, archiveProject };
});
