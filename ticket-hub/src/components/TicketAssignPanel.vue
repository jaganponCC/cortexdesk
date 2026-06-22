<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { frappeCall } from "@/api/frappe";

const props = defineProps<{
  ticketId: string;
  assignees: string[];
  project?: string;
  organization?: string;
  saving?: boolean;
  embedded?: boolean;
}>();

const emit = defineEmits<{ assigned: [] }>();

const agents = ref<{ user: string; label: string; member_role?: string }[]>([]);
const loading = ref(false);
const updating = ref(false);

const currentAssignee = computed(() => props.assignees[0] || null);

async function loadAgents() {
  if (!props.ticketId && !props.project) {
    agents.value = [];
    return;
  }
  loading.value = true;
  try {
    const rows = await frappeCall<
      { name: string; user?: string; agent_name?: string; member_role?: string }[]
    >("helpdesk.api.tenant.get_assignable_agents", {
      ticket_id: props.ticketId,
      organization: props.organization,
      project: props.project,
    });
    agents.value = (rows || []).map((r) => ({
      user: r.user || r.name,
      label: r.agent_name || r.user || r.name,
      member_role: r.member_role || "Agent",
    }));
  } finally {
    loading.value = false;
  }
}

async function onAssigneeChange(user: string | null) {
  if (user === currentAssignee.value) return;
  updating.value = true;
  try {
    await frappeCall("helpdesk.api.ticket.set_ticket_assignee", {
      ticket_id: props.ticketId,
      assignee: user,
    });
    emit("assigned");
  } finally {
    updating.value = false;
  }
}

onMounted(loadAgents);
watch(
  () => [props.ticketId, props.project, props.organization],
  loadAgents
);
</script>

<template>
  <div :class="embedded ? '' : 'pa-3'">
    <v-select
      :model-value="currentAssignee"
      :items="agents"
      item-title="label"
      item-value="user"
      label="Assignee"
      density="compact"
      variant="outlined"
      hide-details
      clearable
      :loading="loading || updating"
      :disabled="!project || saving"
      :hint="!project ? 'Ticket has no project' : undefined"
      persistent-hint
      @update:model-value="onAssigneeChange"
    />
  </div>
</template>
