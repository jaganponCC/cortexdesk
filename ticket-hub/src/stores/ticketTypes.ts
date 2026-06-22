import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall, frappeGetDoc } from "@/api/frappe";

export interface TicketTypeRow {
  name: string;
  description?: string;
  priority?: string;
  disabled?: number;
  is_system?: number;
  cc_organization?: string;
}

export interface TicketTypeForm {
  name: string;
  description: string;
  priority: string;
  disabled: boolean;
}

export const useTicketTypesStore = defineStore("ticketTypes", () => {
  const rows = ref<TicketTypeRow[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetch() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketTypeRow[]>(
        "helpdesk.api.ticket_metadata.get_scoped_ticket_types"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load issue types";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketTypeRow[]>(
        "helpdesk.api.ticket_metadata.list_ticket_types_for_settings"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load issue types";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  function emptyForm(): TicketTypeForm {
    return {
      name: "",
      description: "",
      priority: "",
      disabled: false,
    };
  }

  async function loadForm(name: string): Promise<TicketTypeForm> {
    const doc = await frappeGetDoc<TicketTypeRow>("HD Ticket Type", name);
    return {
      name: doc.name,
      description: doc.description || "",
      priority: doc.priority || "",
      disabled: !!doc.disabled,
    };
  }

  function toPayload(form: TicketTypeForm) {
    return {
      name: form.name.trim(),
      description: form.description.trim(),
      priority: form.priority || undefined,
      disabled: form.disabled ? 1 : 0,
    };
  }

  async function create(form: TicketTypeForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.create_scoped_ticket_type", {
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not create issue type";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function saveExisting(name: string, form: TicketTypeForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.update_ticket_type", {
        name,
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save issue type";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function remove(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.delete_ticket_type", { name });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not delete issue type";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  function typeOptions() {
    return rows.value
      .filter((r) => !r.disabled)
      .map((r) => ({ title: r.name, value: r.name }));
  }

  function isDeletable(row: TicketTypeRow) {
    return !row.is_system;
  }

  return {
    rows,
    loading,
    saving,
    error,
    fetch,
    fetchForSettings,
    emptyForm,
    loadForm,
    create,
    saveExisting,
    remove,
    typeOptions,
    isDeletable,
  };
});
