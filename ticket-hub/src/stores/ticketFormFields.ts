import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall, frappeGetDoc } from "@/api/frappe";

export interface TicketFormFieldRow {
  name: string;
  fieldname: string;
  label: string;
  fieldtype: "Text" | "Dropdown" | "MultiSelect";
  options?: string;
  mandatory?: number;
  show_on_create?: number;
  show_on_detail?: number;
  show_in_list?: number;
  enabled?: number;
  idx?: number;
  cc_organization?: string;
}

export interface TicketFormFieldSchema {
  name: string;
  fieldname: string;
  label: string;
  fieldtype: "Text" | "Dropdown" | "MultiSelect";
  options: string[];
  mandatory: boolean;
  show_on_create: boolean;
  show_on_detail: boolean;
  show_in_list: boolean;
  idx: number;
}

export interface TicketFormFieldForm {
  label: string;
  fieldname: string;
  fieldtype: "Text" | "Dropdown" | "MultiSelect";
  options: string;
  mandatory: boolean;
  show_on_create: boolean;
  show_on_detail: boolean;
  show_in_list: boolean;
  enabled: boolean;
  idx: number;
}

export type CustomFieldValues = Record<string, string | string[]>;

export const useTicketFormFieldsStore = defineStore("ticketFormFields", () => {
  const rows = ref<TicketFormFieldRow[]>([]);
  const schema = ref<TicketFormFieldSchema[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  function emptyForm(): TicketFormFieldForm {
    const maxIdx = Math.max(0, ...rows.value.map((r) => r.idx || 0));
    return {
      label: "",
      fieldname: "",
      fieldtype: "Text",
      options: "",
      mandatory: false,
      show_on_create: true,
      show_on_detail: true,
      show_in_list: false,
      enabled: true,
      idx: maxIdx + 1,
    };
  }

  function toPayload(form: TicketFormFieldForm) {
    return {
      label: form.label.trim(),
      fieldname: form.fieldname.trim().toLowerCase().replace(/\s+/g, "_"),
      fieldtype: form.fieldtype,
      options: form.options.trim(),
      mandatory: form.mandatory ? 1 : 0,
      show_on_create: form.show_on_create ? 1 : 0,
      show_on_detail: form.show_on_detail ? 1 : 0,
      show_in_list: form.show_in_list ? 1 : 0,
      enabled: form.enabled ? 1 : 0,
      idx: Number(form.idx) || 0,
    };
  }

  async function fetchSchema(organization?: string, ticketId?: string) {
    loading.value = true;
    error.value = null;
    try {
      schema.value = await frappeCall<TicketFormFieldSchema[]>(
        "helpdesk.api.ticket_form_fields.get_scoped_ticket_form_schema",
        { organization, ticket_id: ticketId }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load custom fields";
      schema.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketFormFieldRow[]>(
        "helpdesk.api.ticket_form_fields.list_ticket_form_fields_for_settings"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load custom fields";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function loadForm(name: string): Promise<TicketFormFieldForm> {
    const doc = await frappeGetDoc<TicketFormFieldRow>("CC Ticket Form Field", name);
    return {
      label: doc.label || "",
      fieldname: doc.fieldname || "",
      fieldtype: doc.fieldtype || "Text",
      options: doc.options || "",
      mandatory: !!doc.mandatory,
      show_on_create: doc.show_on_create !== 0,
      show_on_detail: doc.show_on_detail !== 0,
      show_in_list: !!doc.show_in_list,
      enabled: doc.enabled !== 0,
      idx: doc.idx || 0,
    };
  }

  async function create(form: TicketFormFieldForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_form_fields.create_scoped_ticket_form_field", {
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetchSchema();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not create field";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function saveExisting(name: string, form: TicketFormFieldForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_form_fields.update_ticket_form_field", {
        name,
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetchSchema();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save field";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function remove(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_form_fields.delete_ticket_form_field", { name });
      await fetchForSettings();
      await fetchSchema();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not delete field";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  function fieldsForCreate() {
    return schema.value.filter((f) => f.show_on_create);
  }

  function fieldsForDetail() {
    return schema.value.filter((f) => f.show_on_detail);
  }

  function fieldsForList() {
    return schema.value.filter((f) => f.show_in_list);
  }

  function parseValues(raw: string | null | undefined): CustomFieldValues {
    if (!raw) return {};
    try {
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch {
      return {};
    }
  }

  function serializeValues(values: CustomFieldValues): string {
    return JSON.stringify(values || {});
  }

  function formatListValue(field: TicketFormFieldSchema, value: unknown): string {
    if (value == null || value === "") return "—";
    if (field.fieldtype === "MultiSelect" && Array.isArray(value)) {
      return value.length ? value.join(", ") : "—";
    }
    return String(value);
  }

  return {
    rows,
    schema,
    loading,
    saving,
    error,
    emptyForm,
    fetchSchema,
    fetchForSettings,
    loadForm,
    create,
    saveExisting,
    remove,
    fieldsForCreate,
    fieldsForDetail,
    fieldsForList,
    parseValues,
    serializeValues,
    formatListValue,
  };
});
