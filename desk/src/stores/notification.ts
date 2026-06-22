import { useAuthStore } from "@/stores/auth";
import { useOrganizationStore } from "@/stores/organization";
import { ListResource, Notification } from "@/types";
import { isCustomerPortal } from "@/utils";
import { createListResource, createResource } from "frappe-ui";
import { defineStore } from "pinia";
import { computed, ref, watch } from "vue";
import { globalStore } from "./globalStore";

export const useNotificationStore = defineStore("notification", () => {
  const authStore = useAuthStore();
  const orgStore = useOrganizationStore();
  const { $socket } = globalStore();

  const visible = ref(false);
  const resource: ListResource<Notification> = createListResource({
    doctype: "HD Notification",
    cache: "Notifications",
    fields: [
      "creation",
      "message",
      "name",
      "notification_type",
      "read",
      "reference_comment",
      "reference_ticket",
      "cc_organization",
      "user_from",
      "user_to",
    ],
    orderBy: "modified desc",
  });
  const clear = createResource({
    url: "helpdesk.helpdesk.doctype.hd_notification.utils.clear",
    auto: false,
    onSuccess: () => resource.reload(),
  });

  const read = (ticket: string) => {
    createResource({
      url: "helpdesk.helpdesk.doctype.hd_notification.utils.clear",
      auto: true,
      params: {
        ticket,
      },
      onSuccess: () => resource.reload(),
    });
  };

  const data = computed(() => resource.data || []);
  const unread = computed(() => data.value.filter((d) => !d.read).length);

  function toggle() {
    visible.value = !visible.value;
  }

  watch(
    () => [
      authStore.hasDeskAccess,
      orgStore.tenancyReady,
      orgStore.activeOrganization,
    ],
    ([hasDeskAccess, tenancyReady]) => {
      if (!hasDeskAccess || !tenancyReady) return;
      resource.filters = {
        user_to: ["=", authStore.userId],
        ...orgStore.notificationListFilter,
      };
      resource.reload();
    },
    { immediate: true }
  );
  $socket.on("helpdesk:comment-reaction-update", () => {
    if (isCustomerPortal.value) return;
    resource.reload();
  });
  $socket.on("helpdesk:notification-update", () => {
    if (isCustomerPortal.value) return;
    resource.reload();
  });
  $socket.on("helpdesk:new-ticket", () => {
    if (isCustomerPortal.value) return;
    resource.reload();
  });

  return {
    clear,
    data,
    toggle,
    read,
    unread,
    visible,
    resource,
  };
});
