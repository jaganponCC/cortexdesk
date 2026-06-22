import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall, frappeGetDoc } from "@/api/frappe";

export interface TicketStatusRow {
  name: string;
  label_agent?: string;
  label_customer?: string;
  category?: string;
  color?: string;
  order?: number;
  enabled?: number;
  different_view?: number;
  cc_organization?: string;
}

export interface TicketStatusForm {
  label_agent: string;
  label_customer: string;
  category: string;
  color: string;
  order: number;
  enabled: boolean;
  different_view: boolean;
}

export const useTicketStatusesStore = defineStore("ticketStatuses", () => {
  const rows = ref<TicketStatusRow[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetch() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketStatusRow[]>(
        "helpdesk.api.ticket_metadata.get_scoped_ticket_statuses"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load statuses";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchForSettings() {
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<TicketStatusRow[]>(
        "helpdesk.api.ticket_metadata.list_ticket_statuses_for_settings"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load statuses";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function loadForm(name: string): Promise<TicketStatusForm> {
    const doc = await frappeGetDoc<TicketStatusRow>("HD Ticket Status", name);
    return {
      label_agent: doc.label_agent || "",
      label_customer: doc.label_customer || doc.label_agent || "",
      category: doc.category || "Open",
      color: doc.color || "Gray",
      order: doc.order || 0,
      enabled: doc.enabled !== 0,
      different_view: !!doc.different_view,
    };
  }

  function emptyForm(): TicketStatusForm {
    const maxOrder = Math.max(0, ...rows.value.map((s) => s.order || 0));
    return {
      label_agent: "",
      label_customer: "",
      category: "Open",
      color: "Gray",
      order: maxOrder + 1,
      enabled: true,
      different_view: false,
    };
  }

  function toPayload(form: TicketStatusForm) {
    return {
      label_agent: form.label_agent.trim(),
      label_customer: form.different_view
        ? form.label_customer.trim()
        : form.label_agent.trim(),
      category: form.category,
      color: form.color,
      order: Number(form.order) || 0,
      enabled: form.enabled ? 1 : 0,
      different_view: form.different_view ? 1 : 0,
    };
  }

  async function saveExisting(name: string, form: TicketStatusForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.update_ticket_status", {
        name,
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save status";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function create(form: TicketStatusForm) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.create_scoped_ticket_status", {
        doc: toPayload(form),
      });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not create status";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function remove(name: string) {
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.ticket_metadata.delete_ticket_status", { name });
      await fetchForSettings();
      await fetch();
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not delete status";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  function getByValue(value: string) {
    return rows.value.find((r) => r.name === value || r.label_agent === value);
  }

  function displayLabel(value: string) {
    return getByValue(value)?.label_agent || value || "—";
  }

  function statusOptions() {
    return rows.value
      .filter((r) => r.enabled !== 0)
      .map((r) => ({
        title: r.label_agent || r.name,
        value: r.name,
      }));
  }

  function isOrgScoped(name: string) {
    const row = rows.value.find((r) => r.name === name);
    return !!row?.cc_organization;
  }

  return {
    rows,
    loading,
    saving,
    error,
    fetch,
    fetchForSettings,
    loadForm,
    emptyForm,
    saveExisting,
    create,
    remove,
    statusOptions,
    getByValue,
    displayLabel,
    isOrgScoped,
  };
});
