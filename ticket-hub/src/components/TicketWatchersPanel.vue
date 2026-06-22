<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { frappeCall } from "@/api/frappe";
import { useToastStore } from "@/stores/toast";

const props = defineProps<{
  ticketId: string;
  project?: string;
  organization?: string;
}>();

const emit = defineEmits<{ updated: [] }>();

const toast = useToastStore();
const enabled = ref(false);
const watchers = ref<string[]>([]);
const selected = ref<string[]>([]);
const candidates = ref<{ user: string; label: string }[]>([]);
const loading = ref(false);
const saving = ref(false);

const labelByUser = computed(() =>
  Object.fromEntries(candidates.value.map((row) => [row.user, row.label]))
);

async function loadWatchers() {
  loading.value = true;
  try {
    const data = await frappeCall<{ enabled: boolean; watchers: string[] }>(
      "helpdesk.api.ticket_builtin_fields.get_ticket_watchers",
      { ticket_id: props.ticketId }
    );
    enabled.value = !!data.enabled;
    watchers.value = data.watchers || [];
    selected.value = [...watchers.value];
  } finally {
    loading.value = false;
  }
}

async function loadCandidates() {
  const rows = await frappeCall<
    { name: string; user?: string; agent_name?: string; member_role?: string }[]
  >("helpdesk.api.tenant.get_assignable_agents", {
    ticket_id: props.ticketId,
    organization: props.organization,
    project: props.project,
  });
  candidates.value = (rows || []).map((row) => ({
    user: row.user || row.name,
    label: row.agent_name || row.user || row.name,
  }));
}

async function saveWatchers() {
  saving.value = true;
  try {
    const result = await frappeCall<{ watchers: string[] }>(
      "helpdesk.api.ticket_builtin_fields.set_ticket_watchers",
      { ticket_id: props.ticketId, watchers: selected.value }
    );
    watchers.value = result.watchers || [];
    selected.value = [...watchers.value];
    toast.success("Watchers updated");
    emit("updated");
  } catch (e) {
    toast.error(e instanceof Error ? e.message : "Failed to update watchers");
  } finally {
    saving.value = false;
  }
}

async function removeWatcher(user: string) {
  selected.value = selected.value.filter((row) => row !== user);
  await saveWatchers();
}

onMounted(async () => {
  await Promise.all([loadWatchers(), loadCandidates()]);
});

watch(
  () => props.ticketId,
  async () => {
    await Promise.all([loadWatchers(), loadCandidates()]);
  }
);
</script>

<template>
  <div v-if="enabled">
    <div class="d-flex flex-wrap gap-1 mb-3">
      <v-chip
        v-for="user in watchers"
        :key="user"
        size="small"
        closable
        @click:close="removeWatcher(user)"
      >
        {{ labelByUser[user] || user }}
      </v-chip>
      <span v-if="!watchers.length" class="text-body-2 text-medium-emphasis">No watchers</span>
    </div>
    <v-select
      v-model="selected"
      :items="candidates"
      item-title="label"
      item-value="user"
      label="Add watchers"
      density="compact"
      variant="outlined"
      hide-details
      multiple
      chips
      closable-chips
      clearable
      :loading="loading"
    />
    <v-btn
      size="small"
      color="primary"
      class="mt-2"
      :loading="saving"
      @click="saveWatchers"
    >
      Save watchers
    </v-btn>
  </div>
</template>
