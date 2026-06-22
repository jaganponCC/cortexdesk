import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useWorkspaceStore } from "./workspace";

export interface MemberProfileFieldRow {
  name: string;
  fieldname: string;
  label: string;
  fieldtype: "Data" | "Select" | "Text";
  options?: string;
  option_list?: string[];
  show_on_create?: number;
  show_in_list?: number;
  show_on_profile?: number;
  enabled?: number;
  idx?: number;
}

export interface MemberProfileFieldForm {
  label: string;
  fieldname: string;
  fieldtype: "Data" | "Select" | "Text";
  options: string;
  show_on_create: boolean;
  show_in_list: boolean;
  show_on_profile: boolean;
  enabled: boolean;
  idx: number;
}

export const useMemberProfileFieldsStore = defineStore("memberProfileFields", () => {
  const rows = ref<MemberProfileFieldRow[]>([]);
  const pickerRows = ref<MemberProfileFieldRow[]>([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<MemberProfileFieldRow[]>(
        "helpdesk.api.member_profile_fields.list_member_profile_fields_for_settings"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load member profile fields";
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
      pickerRows.value = await frappeCall<MemberProfileFieldRow[]>(
        "helpdesk.api.member_profile_fields.list_member_profile_fields",
        { organization: org }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load member profile fields";
      pickerRows.value = [];
    } finally {
      loading.value = false;
    }
  }

  function emptyForm(): MemberProfileFieldForm {
    return {
      label: "",
      fieldname: "",
      fieldtype: "Data",
      options: "",
      show_on_create: true,
      show_in_list: false,
      show_on_profile: true,
      enabled: true,
      idx: 0,
    };
  }

  function toForm(row: MemberProfileFieldRow): MemberProfileFieldForm {
    return {
      label: row.label,
      fieldname: row.fieldname,
      fieldtype: row.fieldtype,
      options: row.options || "",
      show_on_create: row.show_on_create !== 0,
      show_in_list: row.show_in_list !== 0,
      show_on_profile: row.show_on_profile !== 0,
      enabled: row.enabled !== 0,
      idx: row.idx ?? 0,
    };
  }

  async function create(form: MemberProfileFieldForm) {
    await frappeCall("helpdesk.api.member_profile_fields.create_member_profile_field", {
      doc: {
        label: form.label.trim(),
        fieldname: form.fieldname.trim().toLowerCase(),
        fieldtype: form.fieldtype,
        options: form.fieldtype === "Select" ? form.options : "",
        show_on_create: form.show_on_create ? 1 : 0,
        show_in_list: form.show_in_list ? 1 : 0,
        show_on_profile: form.show_on_profile ? 1 : 0,
        enabled: form.enabled ? 1 : 0,
        idx: form.idx,
      },
    });
    await fetchForSettings();
    await fetchForPicker();
  }

  async function saveExisting(name: string, form: MemberProfileFieldForm) {
    await frappeCall("helpdesk.api.member_profile_fields.update_member_profile_field", {
      name,
      doc: {
        label: form.label.trim(),
        fieldtype: form.fieldtype,
        options: form.fieldtype === "Select" ? form.options : "",
        show_on_create: form.show_on_create ? 1 : 0,
        show_in_list: form.show_in_list ? 1 : 0,
        show_on_profile: form.show_on_profile ? 1 : 0,
        enabled: form.enabled ? 1 : 0,
        idx: form.idx,
      },
    });
    await fetchForSettings();
    await fetchForPicker();
  }

  async function remove(name: string) {
    await frappeCall("helpdesk.api.member_profile_fields.delete_member_profile_field", { name });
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
