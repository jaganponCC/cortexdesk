import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useWorkspaceStore } from "./workspace";

export interface MemberRoleRow {
  name: string;
  role_name: string;
  permission_tier: "Agent" | "Developer" | "Customer";
  sort_order?: number;
  is_system?: number;
  active?: number;
  cc_organization?: string;
}

export interface MemberRoleForm {
  role_name: string;
  permission_tier: "Agent" | "Developer" | "Customer";
  sort_order: number;
  active: boolean;
}

export const useMemberRolesStore = defineStore("memberRoles", () => {
  const rows = ref<MemberRoleRow[]>([]);
  const pickerRows = ref<MemberRoleRow[]>([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<MemberRoleRow[]>(
        "helpdesk.api.member_roles.list_member_roles_for_settings"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load member roles";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchForPicker(organization?: string) {
    const ws = useWorkspaceStore();
    const org = organization || ws.activeOrganization;
    if (!org) {
      pickerRows.value = [];
      return;
    }
    loading.value = true;
    error.value = null;
    try {
      pickerRows.value = await frappeCall<MemberRoleRow[]>(
        "helpdesk.api.member_roles.get_scoped_member_roles",
        { organization: org }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load member roles";
      pickerRows.value = [];
    } finally {
      loading.value = false;
    }
  }

  function emptyForm(): MemberRoleForm {
    return {
      role_name: "",
      permission_tier: "Customer",
      sort_order: 0,
      active: true,
    };
  }

  function toForm(row: MemberRoleRow): MemberRoleForm {
    return {
      role_name: row.role_name,
      permission_tier: row.permission_tier,
      sort_order: row.sort_order ?? 0,
      active: row.active !== 0,
    };
  }

  async function create(form: MemberRoleForm) {
    await frappeCall("helpdesk.api.member_roles.create_scoped_member_role", {
      doc: {
        role_name: form.role_name.trim(),
        permission_tier: form.permission_tier,
        sort_order: form.sort_order,
        active: form.active ? 1 : 0,
      },
    });
    await fetchForSettings();
    await fetchForPicker();
  }

  async function saveExisting(name: string, form: MemberRoleForm) {
    await frappeCall("helpdesk.api.member_roles.update_member_role", {
      name,
      doc: {
        role_name: form.role_name.trim(),
        permission_tier: form.permission_tier,
        sort_order: form.sort_order,
        active: form.active ? 1 : 0,
      },
    });
    await fetchForSettings();
    await fetchForPicker();
  }

  async function remove(name: string) {
    await frappeCall("helpdesk.api.member_roles.delete_member_role", { name });
    await fetchForSettings();
    await fetchForPicker();
  }

  return {
    rows,
    pickerRows,
    loading,
    error,
    fetchForSettings,
    fetchForPicker,
    emptyForm,
    toForm,
    create,
    saveExisting,
    remove,
  };
});
