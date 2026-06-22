import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";

export interface BuiltinFieldSchema {
  name: string;
  fieldname: string;
  label: string;
  fieldtype: string;
  options: string[];
  mandatory: boolean;
  show_on_create: boolean;
  show_on_detail: boolean;
  show_in_list: boolean;
  idx: number;
  enabled?: boolean;
}

export interface BuiltinFieldForm {
  fieldname: string;
  label: string;
  options: string;
  mandatory: boolean;
  show_on_create: boolean;
  show_on_detail: boolean;
  show_in_list: boolean;
  enabled: boolean;
  idx: number;
}

export type BuiltinFieldValues = Record<string, string | number | boolean | string[] | null>;

export const useTicketBuiltinFieldsStore = defineStore("ticketBuiltinFields", () => {
  const rows = ref<BuiltinFieldSchema[]>([]);
  const available = ref<{ fieldname: string; label: string; fieldtype: string }[]>([]);
  const schema = ref<BuiltinFieldSchema[]>([]);
  const orgSchema = ref<BuiltinFieldSchema[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  function filterBySurface(
    rows: BuiltinFieldSchema[],
    surface: "create" | "detail" | "list"
  ) {
    if (surface === "create") {
      return rows.filter((row) => row.show_on_create);
    }
    if (surface === "detail") {
      return rows.filter((row) => row.show_on_detail);
    }
    return rows.filter((row) => row.show_in_list);
  }

  function orgField(fieldname: string) {
    return orgSchema.value.find((row) => row.fieldname === fieldname);
  }

  function isFieldEnabled(fieldname: string) {
    const row = orgField(fieldname);
    return !!row && row.enabled !== false;
  }

  function emptyForm(fieldname = "", label = ""): BuiltinFieldForm {
    const maxIdx = Math.max(0, ...rows.value.map((r) => r.idx || 0));
    return {
      fieldname,
      label,
      options: "",
      mandatory: false,
      show_on_create: false,
      show_on_detail: true,
      show_in_list: false,
      enabled: true,
      idx: maxIdx + 1,
    };
  }

  async function fetchSchema(organization?: string, surface?: "create" | "detail" | "list") {
    loading.value = true;
    try {
      orgSchema.value = await frappeCall<BuiltinFieldSchema[]>(
        "helpdesk.api.ticket_builtin_fields.get_scoped_ticket_builtin_fields",
        { organization }
      );
      schema.value = surface ? filterBySurface(orgSchema.value, surface) : orgSchema.value;
      return schema.value;
    } catch (e) {
      orgSchema.value = [];
      schema.value = [];
      error.value = e instanceof Error ? e.message : "Failed to load issue fields";
      return [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      const data = await frappeCall<{
        rows: BuiltinFieldSchema[];
        available: { fieldname: string; label: string; fieldtype: string }[];
      }>("helpdesk.api.ticket_builtin_fields.list_ticket_builtin_fields_for_settings");
      rows.value = data.rows || [];
      available.value = data.available || [];
    } catch (e) {
      rows.value = [];
      available.value = [];
      error.value = e instanceof Error ? e.message : "Failed to load settings";
    } finally {
      loading.value = false;
    }
  }

  async function create(form: BuiltinFieldForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_builtin_fields.create_scoped_ticket_builtin_field", {
        fieldname: form.fieldname,
        label: form.label.trim(),
        options: form.options.trim(),
        mandatory: form.mandatory ? 1 : 0,
        show_on_create: form.show_on_create ? 1 : 0,
        show_on_detail: form.show_on_detail ? 1 : 0,
        show_in_list: form.show_in_list ? 1 : 0,
        enabled: form.enabled ? 1 : 0,
        idx: form.idx,
      });
      await fetchForSettings();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to add field";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function saveExisting(name: string, form: BuiltinFieldForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_builtin_fields.update_ticket_builtin_field", {
        name,
        label: form.label.trim(),
        options: form.options.trim(),
        mandatory: form.mandatory ? 1 : 0,
        show_on_create: form.show_on_create ? 1 : 0,
        show_on_detail: form.show_on_detail ? 1 : 0,
        show_in_list: form.show_in_list ? 1 : 0,
        enabled: form.enabled ? 1 : 0,
        idx: form.idx,
      });
      await fetchForSettings();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to save field";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function remove(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_builtin_fields.delete_ticket_builtin_field", { name });
      await fetchForSettings();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to remove field";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  function fieldsForCreate() {
    return schema.value.filter((f) => f.show_on_create);
  }

  function planningFieldsForCreate() {
    return fieldsForCreate().filter((f) => !["assignee", "watchers"].includes(f.fieldname));
  }

  function fieldsForDetail() {
    return schema.value.filter((f) => f.show_on_detail);
  }

  function showAssigneeOnCreate() {
    return isFieldEnabled("assignee");
  }

  function showWatchersOnCreate() {
    return isFieldEnabled("watchers");
  }

  function showWatchersOnDetail() {
    return isFieldEnabled("watchers") && fieldsForDetail().some((f) => f.fieldname === "watchers");
  }

  return {
    rows,
    available,
    schema,
    orgSchema,
    loading,
    saving,
    error,
    emptyForm,
    fetchSchema,
    fetchForSettings,
    create,
    saveExisting,
    remove,
    fieldsForCreate,
    planningFieldsForCreate,
    fieldsForDetail,
    isFieldEnabled,
    showAssigneeOnCreate,
    showWatchersOnCreate,
    showWatchersOnDetail,
  };
});
