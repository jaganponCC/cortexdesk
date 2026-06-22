import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";

export interface PortalTicket {
  name: string;
  subject: string;
  status: string;
  priority?: string;
  modified: string;
  creation: string;
}

export const useCustomerPortalStore = defineStore("customerPortal", () => {
  const tickets = ref<PortalTicket[]>([]);
  const current = ref<{
    name: string;
    subject: string;
    status: string;
    priority?: string;
    description?: string;
    modified: string;
    creation: string;
  } | null>(null);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetchTickets() {
    loading.value = true;
    error.value = null;
    try {
      tickets.value = await frappeCall<PortalTicket[]>(
        "helpdesk.api.customer_portal.list_my_tickets"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load tickets";
      tickets.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function loadTicket(id: string) {
    loading.value = true;
    error.value = null;
    try {
      current.value = await frappeCall("helpdesk.api.customer_portal.get_my_ticket", {
        name: id,
      });
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load ticket";
      current.value = null;
    } finally {
      loading.value = false;
    }
  }

  async function createTicket(subject: string, description: string, priority?: string) {
    saving.value = true;
    error.value = null;
    try {
      const result = await frappeCall<{ name: string }>(
        "helpdesk.api.customer_portal.create_my_ticket",
        { subject, description, priority }
      );
      await fetchTickets();
      return result.name;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to create ticket";
      return null;
    } finally {
      saving.value = false;
    }
  }

  async function reply(message: string) {
    if (!current.value) return false;
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.customer_portal.reply_to_my_ticket", {
        ticket: current.value.name,
        message,
      });
      await loadTicket(current.value.name);
      return true;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to send reply";
      return false;
    } finally {
      saving.value = false;
    }
  }

  return {
    tickets,
    current,
    loading,
    saving,
    error,
    fetchTickets,
    loadTicket,
    createTicket,
    reply,
  };
});
