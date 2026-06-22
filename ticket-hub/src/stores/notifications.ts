import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { frappeCall, frappeGetList } from "@/api/frappe";
import { getBoot } from "@/api/frappe";
import { getSocket, initSocket } from "@/api/socket";
import { useWorkspaceStore } from "@/stores/workspace";

export interface NotificationRow {
  name: string;
  message?: string;
  read?: number;
  reference_ticket?: string;
  creation?: string;
  notification_type?: string;
  user_from?: string;
}

export const useNotificationsStore = defineStore("notifications", () => {
  const rows = ref<NotificationRow[]>([]);
  const loading = ref(false);
  const subscribed = ref(false);

  const unreadCount = computed(
    () => rows.value.filter((r) => Number(r.read) !== 1).length
  );

  function orgFilter(): Record<string, string> {
    const ws = useWorkspaceStore();
    if (!ws.context?.tenancy_ready) return {};
    const org = ws.activeOrganization;
    if (org) return { cc_organization: org };
    if (
      ws.context?.is_global_administrator &&
      ws.context.cortexcraft_organization
    ) {
      return { cc_organization: ws.context.cortexcraft_organization };
    }
    return {};
  }

  async function fetch() {
    loading.value = true;
    try {
      const user = getBoot().session_user;
      rows.value = await frappeGetList<NotificationRow>("HD Notification", {
        fields: [
          "name",
          "message",
          "read",
          "reference_ticket",
          "creation",
          "notification_type",
          "user_from",
        ],
        filters: { user_to: user, ...orgFilter() },
        limit: 100,
        order_by: "modified desc",
      });
    } finally {
      loading.value = false;
    }
  }

  function subscribe() {
    if (subscribed.value) return;
    subscribed.value = true;
    initSocket();
    const socket = getSocket();
    const reload = () => {
      void fetch();
    };
    socket.on("helpdesk:notification-update", reload);
    socket.on("helpdesk:new-ticket", reload);
    socket.on("helpdesk:comment-reaction-update", reload);
    void fetch();
  }

  async function markAllRead() {
    await frappeCall("helpdesk.helpdesk.doctype.hd_notification.utils.clear", {});
    await fetch();
  }

  async function markTicketRead(ticket: string) {
    if (!ticket) return;
    await frappeCall("helpdesk.helpdesk.doctype.hd_notification.utils.clear", {
      ticket,
    });
    rows.value = rows.value.map((row) =>
      row.reference_ticket === ticket ? { ...row, read: 1 } : row
    );
  }

  return {
    rows,
    loading,
    unreadCount,
    fetch,
    subscribe,
    markAllRead,
    markTicketRead,
  };
});
