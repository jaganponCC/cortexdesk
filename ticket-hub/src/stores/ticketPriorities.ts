import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall, frappeGetDoc } from "@/api/frappe";

export interface TicketPriorityRow {
  name: string;
  integer_value?: number;
  description?: string;
  disabled?: number;
  cc_organization?: string;
}

export interface TicketPriorityForm {
  name: string;
  integer_value: number;
  description: string;
  disabled: boolean;
}

export const useTicketPrioritiesStore = defineStore("ticketPriorities", () => {
  const rows = ref<TicketPriorityRow[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetch() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketPriorityRow[]>(
        "helpdesk.api.ticket_metadata.get_scoped_ticket_priorities"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load priorities";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketPriorityRow[]>(
        "helpdesk.api.ticket_metadata.list_ticket_priorities_for_settings"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load priorities";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  function emptyForm(): TicketPriorityForm {
    const maxVal = Math.max(0, ...rows.value.map((r) => r.integer_value || 0));
    return {
      name: "",
      integer_value: maxVal + 1,
      description: "",
      disabled: false,
    };
  }

  async function loadForm(name: string): Promise<TicketPriorityForm> {
    const doc = await frappeGetDoc<TicketPriorityRow>("HD Ticket Priority", name);
    return {
      name: doc.name,
      integer_value: doc.integer_value || 0,
      description: doc.description || "",
      disabled: !!doc.disabled,
    };
  }

  function toPayload(form: TicketPriorityForm) {
    return {
      name: form.name.trim(),
      integer_value: Number(form.integer_value) || 0,
      description: form.description.trim(),
      disabled: form.disabled ? 1 : 0,
    };
  }

  async function create(form: TicketPriorityForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.create_scoped_ticket_priority", {
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not create priority";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function saveExisting(name: string, form: TicketPriorityForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.update_ticket_priority", {
        name,
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save priority";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function remove(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.delete_ticket_priority", { name });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not delete priority";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  function priorityOptions() {
    return rows.value
      .filter((r) => !r.disabled)
      .map((r) => ({ title: r.name, value: r.name }));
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
    priorityOptions,
  };
});
