<template>
  <TicketStatusesList
    v-if="step === 'list'"
    @update:step="updateStep"
    @edit="editStatus"
  />
  <TicketStatusEdit
    v-else
    :key="statusName || '__new__'"
    :status-name="statusName"
    @update:step="updateStep"
  />
</template>

<script setup lang="ts">
import { onUnmounted, provide, ref } from "vue";
import TicketStatusEdit from "./TicketStatusEdit.vue";
import TicketStatusesList from "./TicketStatusesList.vue";
import { useTicketStatusStore } from "@/stores/ticketStatus";

type Step = "list" | "edit";

const step = ref<Step>("list");
const statusName = ref("");
const { statuses } = useTicketStatusStore();

provide("ticketStatusesResource", statuses);

function updateStep(newStep: Step) {
  step.value = newStep;
  if (newStep === "list") {
    statusName.value = "";
    statuses.reload();
  }
}

function editStatus(name: string) {
  statusName.value = name;
  step.value = "edit";
}

onUnmounted(() => {
  statuses.reload();
});
</script>
