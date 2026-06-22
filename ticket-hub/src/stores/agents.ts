import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall, frappeGetDoc } from "@/api/frappe";

export interface AgentRow {
  row_key: string;
  organization: string;
  organization_name: string;
  name: string;
  user: string;
  agent_name?: string;
  is_active?: number;
  user_image?: string;
  member_role?: string;
  cc_member_role?: string;
  role_label?: string;
}

export const useAgentsStore = defineStore("agents", () => {
  const rows = ref<AgentRow[]>([]);
  const roleByUser = ref<Record<string, "Agent" | "Manager">>({});
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function loadRoles(users: string[]) {
    const uniqueUsers = [...new Set(users)];
    const entries = await Promise.all(
      uniqueUsers.map(async (user) => {
        try {
          const doc = await frappeGetDoc<{ roles?: { role: string }[] }>("User", user);
          const roles = (doc.roles || []).map((r) => r.role);
          const role: "Agent" | "Manager" = roles.includes("Agent Manager")
            ? "Manager"
            : "Agent";
          return [user, role] as const;
        } catch {
          return [user, "Agent" as const] as const;
        }
      })
    );
    roleByUser.value = Object.fromEntries(entries);
  }

  async function fetch(activeOnly?: boolean) {
    loading.value = true;
    error.value = null;
    try {
      const activeOnlyArg =
        activeOnly === true ? 1 : activeOnly === false ? 0 : undefined;
      rows.value = await frappeCall<AgentRow[]>(
        "helpdesk.api.tenant.list_scoped_helpdesk_admins",
        activeOnlyArg === undefined ? {} : { active_only: activeOnlyArg }
      );
      await loadRoles(rows.value.map((r) => r.user));
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load admins";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  function getRole(user: string) {
    return roleByUser.value[user] || "Agent";
  }

  async function setActive(organization: string, user: string, isActive: boolean) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.update_scoped_helpdesk_admin_active", {
        organization,
        user,
        active: isActive ? 1 : 0,
      });
      const row = rows.value.find(
        (r) => r.organization === organization && r.user === user
      );
      if (row) row.is_active = isActive ? 1 : 0;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not update admin";
    } finally {
      saving.value = false;
    }
  }

  async function setRole(user: string, newRole: "Agent" | "Manager") {
    if (getRole(user) === newRole) return;
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.helpdesk.doctype.hd_agent.hd_agent.update_agent_role", {
        user,
        new_role: newRole,
      });
      roleByUser.value[user] = newRole;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not update role";
    } finally {
      saving.value = false;
    }
  }

  return {
    rows,
    roleByUser,
    loading,
    saving,
    error,
    fetch,
    getRole,
    setActive,
    setRole,
  };
});
