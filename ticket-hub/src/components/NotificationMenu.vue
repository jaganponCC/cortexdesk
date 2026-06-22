<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import type { NotificationRow } from "@/stores/notifications";
import { useNotificationsStore } from "@/stores/notifications";

const router = useRouter();
const notifications = useNotificationsStore();
const open = ref(false);

function label(row: NotificationRow) {
  if (row.message) return row.message;
  switch (row.notification_type) {
    case "New Ticket":
      return "New ticket in your organisation";
    case "Assignment":
      return "Ticket assigned to you";
    case "Mention":
      return "You were mentioned on a ticket";
    default:
      return row.notification_type || "Notification";
  }
}

async function openTicket(row: NotificationRow) {
  if (!row.reference_ticket) return;
  open.value = false;
  await notifications.markTicketRead(row.reference_ticket);
  await router.push({
    name: "ticket-detail",
    params: { id: row.reference_ticket },
  });
}

function viewAll() {
  open.value = false;
  router.push({ name: "notifications" });
}
</script>

<template>
  <v-menu v-model="open" :close-on-content-click="false" location="bottom end" width="360">
    <template #activator="{ props: menuProps }">
      <slot name="activator" :props="menuProps" />
    </template>

    <v-card>
      <v-card-title class="d-flex align-center justify-space-between py-2 px-3">
        <span class="text-subtitle-1 font-weight-bold">Notifications</span>
        <div class="d-flex gap-1">
          <v-btn
            v-if="notifications.rows.length"
            icon="mdi-check-all"
            size="small"
            variant="text"
            aria-label="Mark all notifications read"
            :loading="notifications.loading"
            @click="notifications.markAllRead"
          />
          <v-btn
            icon="mdi-open-in-new"
            size="small"
            variant="text"
            aria-label="View all notifications"
            @click="viewAll"
          />
        </div>
      </v-card-title>

      <v-divider />

      <v-list v-if="notifications.rows.length" density="compact" class="py-0" max-height="360">
        <v-list-item
          v-for="row in notifications.rows"
          :key="row.name"
          :class="{ 'bg-surface-variant': Number(row.read) !== 1 }"
          @click="openTicket(row)"
        >
          <template #prepend>
            <v-icon
              :icon="
                row.notification_type === 'New Ticket'
                  ? 'mdi-ticket-plus-outline'
                  : row.notification_type === 'Assignment'
                    ? 'mdi-account-arrow-right-outline'
                    : 'mdi-bell-outline'
              "
              size="small"
            />
          </template>
          <v-list-item-title class="text-body-2">
            {{ label(row) }}
          </v-list-item-title>
          <v-list-item-subtitle class="text-caption">
            <span v-if="row.reference_ticket">#{{ row.reference_ticket }}</span>
            <span v-if="row.reference_ticket && row.creation"> · </span>
            <span v-if="row.creation">{{ row.creation }}</span>
          </v-list-item-subtitle>
        </v-list-item>
      </v-list>

      <v-card-text v-else class="text-center text-medium-emphasis py-6">
        No new notifications
      </v-card-text>
    </v-card>
  </v-menu>
</template>
