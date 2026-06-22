<script setup lang="ts">
import { computed } from "vue";
import { resolveStatusBadge } from "@/utils/statusColors";
import { useTicketStatusesStore } from "@/stores/ticketStatuses";

const props = defineProps<{
  status: string;
}>();

const statuses = useTicketStatusesStore();

const badge = computed(() => {
  const row = statuses.getByValue(props.status);
  const label = row?.label_agent || props.status;
  return resolveStatusBadge(label, row?.color);
});
</script>

<template>
  <span
    class="status-badge"
    :class="badge.className"
    role="status"
    :aria-label="`Status: ${badge.label}`"
  >
    {{ badge.label }}
  </span>
</template>
