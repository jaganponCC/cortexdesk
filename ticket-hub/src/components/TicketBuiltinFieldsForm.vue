<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { frappeCall, frappeGetList } from "@/api/frappe";
import type { BuiltinFieldSchema } from "@/stores/ticketBuiltinFields";

const props = defineProps<{
  fields: BuiltinFieldSchema[];
  modelValue: Record<string, string | number | boolean | string[] | null | undefined>;
  project?: string;
  organization?: string;
  assignee?: string | null;
  watchers?: string[];
}>();

const emit = defineEmits<{
  "update:modelValue": [Record<string, string | number | boolean | string[] | null | undefined>];
  "update:assignee": [string | null];
  "update:watchers": [string[]];
}>();

const agents = ref<{ user: string; label: string; member_role?: string }[]>([]);
const teams = ref<{ title: string; value: string }[]>([]);
const loadingAgents = ref(false);

const nativeFields = computed(() =>
  props.fields.filter((f) => !["assignee", "watchers"].includes(f.fieldname))
);

const showAssignee = computed(() => props.fields.some((f) => f.fieldname === "assignee"));
const showWatchers = computed(() => props.fields.some((f) => f.fieldname === "watchers"));

const pickerItems = computed(() => agents.value);

function updateField(fieldname: string, value: string | number | boolean | null) {
  emit("update:modelValue", { ...props.modelValue, [fieldname]: value });
}

async function loadAgents() {
  if (!props.project && !props.organization) {
    agents.value = [];
    return;
  }
  loadingAgents.value = true;
  try {
    const rows = await frappeCall<
      { name: string; agent_name?: string; member_role?: string }[]
    >("helpdesk.api.tenant.get_assignable_agents", {
      organization: props.organization,
      project: props.project,
    });
    agents.value = (rows || []).map((r) => ({
      user: (r as { user?: string }).user || r.name,
      label: r.agent_name || r.name,
      member_role: r.member_role || "Agent",
    }));
  } finally {
    loadingAgents.value = false;
  }
}

async function loadTeams() {
  const rows = await frappeGetList<{ name: string; team_name?: string }>("HD Team", {
    fields: ["name", "team_name"],
    limit: 100,
  });
  teams.value = (rows || []).map((row) => ({
    title: row.team_name || row.name,
    value: row.name,
  }));
}

onMounted(() => {
  void loadAgents();
  void loadTeams();
});

watch(
  () => [props.project, props.organization],
  () => {
    void loadAgents();
    void loadTeams();
  }
);
</script>

<template>
  <div v-if="fields.length" class="ticket-builtin-fields">
    <v-row dense>
      <v-col
        v-for="field in nativeFields"
        :key="field.fieldname"
        cols="12"
        :md="field.fieldtype === 'Check' ? 6 : 12"
      >
        <v-checkbox
          v-if="field.fieldtype === 'Check'"
          :model-value="!!modelValue[field.fieldname]"
          :label="field.label"
          density="compact"
          hide-details
          @update:model-value="updateField(field.fieldname, $event ? 1 : 0)"
        />

        <v-select
          v-else-if="field.fieldtype === 'Select' && field.options.length"
          :model-value="(modelValue[field.fieldname] as string) || ''"
          :items="field.options"
          :label="field.label"
          density="compact"
          variant="outlined"
          hide-details
          :required="field.mandatory"
          clearable
          @update:model-value="updateField(field.fieldname, $event || null)"
        />

        <v-select
          v-else-if="field.fieldname === 'agent_group'"
          :model-value="(modelValue[field.fieldname] as string) || ''"
          :items="teams"
          item-title="title"
          item-value="value"
          :label="field.label"
          density="compact"
          variant="outlined"
          hide-details
          :required="field.mandatory"
          clearable
          @update:model-value="updateField(field.fieldname, $event || null)"
        />

        <v-text-field
          v-else-if="field.fieldtype === 'Date'"
          :model-value="(modelValue[field.fieldname] as string) || ''"
          :label="field.label"
          type="date"
          density="compact"
          variant="outlined"
          hide-details
          :required="field.mandatory"
          @update:model-value="updateField(field.fieldname, $event || null)"
        />

        <v-text-field
          v-else-if="field.fieldtype === 'Float' || field.fieldtype === 'Int'"
          :model-value="modelValue[field.fieldname] as number | undefined"
          :label="field.label"
          type="number"
          :min="0"
          :step="field.fieldtype === 'Float' ? 0.25 : 1"
          density="compact"
          variant="outlined"
          hide-details
          :required="field.mandatory"
          @update:model-value="updateField(field.fieldname, $event === '' ? null : Number($event))"
        />

        <v-text-field
          v-else
          :model-value="(modelValue[field.fieldname] as string) || ''"
          :label="field.label"
          density="compact"
          variant="outlined"
          hide-details
          :required="field.mandatory"
          @update:model-value="updateField(field.fieldname, $event || null)"
        />
      </v-col>

      <v-col v-if="showAssignee" cols="12" md="6">
        <v-select
          :model-value="assignee || null"
          :items="pickerItems"
          item-title="label"
          item-value="user"
          label="Assignee"
          density="compact"
          variant="outlined"
          hide-details
          clearable
          :loading="loadingAgents"
          :disabled="!project"
          :hint="!project ? 'Select a project first' : undefined"
          persistent-hint
          @update:model-value="emit('update:assignee', $event || null)"
        />
      </v-col>

      <v-col v-if="showWatchers" cols="12" md="6">
        <v-select
          :model-value="watchers || []"
          :items="pickerItems"
          item-title="label"
          item-value="user"
          label="Watchers"
          density="compact"
          variant="outlined"
          hide-details
          multiple
          chips
          closable-chips
          clearable
          :loading="loadingAgents"
          :disabled="!project"
          @update:model-value="emit('update:watchers', $event || [])"
        />
      </v-col>
    </v-row>
  </div>
</template>
