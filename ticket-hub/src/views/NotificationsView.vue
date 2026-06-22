<script setup lang="ts">
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import type { NotificationRow } from "@/stores/notifications";
import { useNotificationsStore } from "@/stores/notifications";

const router = useRouter();
const notifications = useNotificationsStore();

onMounted(() => {
  if (!notifications.subscribed) {
    notifications.subscribe();
  } else {
    void notifications.fetch();
  }
});

function label(row: NotificationRow) {
  if (row.message) return row.message;
  return row.notification_type || row.name;
}

async function open(row: NotificationRow) {
  if (!row.reference_ticket) return;
  await notifications.markTicketRead(row.reference_ticket);
  await router.push({
    name: "ticket-detail",
    params: { id: row.reference_ticket },
  });
}
</script>

<template>
  <v-card>
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-h6 font-weight-bold">Notifications</span>
      <v-btn
        size="small"
        variant="tonal"
        :loading="notifications.loading"
        @click="notifications.markAllRead"
      >
        Mark all read
      </v-btn>
    </v-card-title>
    <v-list>
      <v-list-item
        v-for="row in notifications.rows"
        :key="row.name"
        :title="label(row)"
        :subtitle="row.reference_ticket ? `#${row.reference_ticket} · ${row.creation || ''}` : row.creation"
        :class="{ 'font-weight-bold': Number(row.read) !== 1 }"
        @click="open(row)"
      />
      <v-list-item v-if="!notifications.rows.length" title="No notifications" />
    </v-list>
  </v-card>
</template>
