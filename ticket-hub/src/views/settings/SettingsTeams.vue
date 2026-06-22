<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  frappeCall,
  frappeGetDoc,
  frappeGetList,
  frappeInsert,
  frappeSetValues,
} from "@/api/frappe";
import IconActionButton from "@/components/IconActionButton.vue";

interface TeamRow {
  name: string;
  team_name?: string;
  disabled?: number;
  ignore_restrictions?: number;
}

interface AgentOption {
  title: string;
  value: string;
}

const rows = ref<TeamRow[]>([]);
const agentOptions = ref<AgentOption[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const dialog = ref(false);
const editing = ref<string | null>(null);
const form = reactive({
  team_name: "",
  disabled: false,
  ignore_restrictions: false,
  users: [] as string[],
});

async function loadAgents() {
  const agents = await frappeGetList<{ name: string; agent_name?: string }>("HD Agent", {
    fields: ["name", "agent_name"],
    filters: { is_active: 1 },
    limit: 200,
    order_by: "agent_name asc",
  });
  agentOptions.value = agents.map((a) => ({
    title: a.agent_name || a.name,
    value: a.name,
  }));
}

async function fetch() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeGetList<TeamRow>("HD Team", {
      fields: ["name", "team_name", "disabled", "ignore_restrictions"],
      limit: 200,
      order_by: "modified desc",
    });
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load teams";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function resetForm(doc?: TeamRow & { users?: { user: string }[] }) {
  form.team_name = doc?.team_name || "";
  form.disabled = !!doc?.disabled;
  form.ignore_restrictions = !!doc?.ignore_restrictions;
  form.users = (doc?.users || []).map((u) => u.user).filter(Boolean);
}

function openCreate() {
  editing.value = null;
  resetForm();
  dialog.value = true;
}

async function openEdit(name: string) {
  editing.value = name;
  const doc = await frappeGetDoc<TeamRow & { users?: { user: string }[] }>("HD Team", name);
  resetForm(doc);
  dialog.value = true;
}

async function save() {
  if (!form.team_name.trim()) {
    error.value = "Team name is required";
    return;
  }
  if (!form.users.length) {
    error.value = "At least one team member is required";
    return;
  }

  saving.value = true;
  error.value = null;
  const payload = {
    team_name: form.team_name.trim(),
    disabled: form.disabled ? 1 : 0,
    ignore_restrictions: form.ignore_restrictions ? 1 : 0,
    users: form.users.map((user) => ({ user })),
  };

  try {
    if (editing.value) {
      await frappeSetValues("HD Team", editing.value, payload);
    } else {
      await frappeInsert({ doctype: "HD Team", ...payload });
    }
    dialog.value = false;
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
  } finally {
    saving.value = false;
  }
}

async function remove(name: string) {
  if (!confirm(`Delete team ${name}?`)) return;
  saving.value = true;
  error.value = null;
  try {
    await frappeCall("frappe.client.delete", { doctype: "HD Team", name });
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Delete failed";
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  await Promise.all([fetch(), loadAgents()]);
});
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <span class="text-subtitle-1 font-weight-bold">Teams</span>
      <v-btn size="small" color="primary" prepend-icon="mdi-plus" @click="openCreate">
        New team
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="rows"
      :loading="loading"
      density="compact"
      :headers="[
        { title: 'Team name', key: 'team_name' },
        { title: 'Disabled', key: 'disabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.disabled="{ item }">
        <v-chip size="x-small" :color="item.disabled ? 'secondary' : 'success'" variant="tonal">
          {{ item.disabled ? "Yes" : "No" }}
        </v-chip>
      </template>
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton
            label="Edit"
            icon="mdi-pencil-outline"
            @click="openEdit(String(item.name))"
          />
          <IconActionButton
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="remove(String(item.name))"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert v-if="error && !dialog" type="error" variant="tonal" :text="error" class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="560" persistent>
    <v-card>
      <v-card-title>{{ editing ? "Edit team" : "New team" }}</v-card-title>
      <v-card-text>
        <v-text-field
          v-model="form.team_name"
          label="Team name"
          density="compact"
          required
          class="mb-2"
        />
        <v-select
          v-model="form.users"
          :items="agentOptions"
          item-title="title"
          item-value="value"
          label="Members"
          density="compact"
          multiple
          chips
          closable-chips
          required
          class="mb-2"
        />
        <v-switch
          v-model="form.disabled"
          label="Disabled"
          color="primary"
          density="compact"
          class="mb-2"
        />
        <v-switch
          v-model="form.ignore_restrictions"
          label="Ignore restrictions"
          color="primary"
          density="compact"
        />
        <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mt-3" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
