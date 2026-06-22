<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { frappeCall } from "@/api/frappe";
import IconActionButton from "@/components/IconActionButton.vue";

interface RuleRow {
  name: string;
  description?: string;
  disabled?: number;
  priority?: number;
  rule?: string;
  users_exists?: number;
}

const rows = ref<RuleRow[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const dialog = ref(false);
const editing = ref<string | null>(null);

const form = reactive({
  name: "",
  description: "",
  disabled: false,
  priority: 0,
  rule: "Round Robin",
  assign_condition: "",
  unassign_condition: "",
  users: "",
});

const ruleOptions = ["Round Robin", "Load Balancing", "Based on Field"];

async function fetch() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeCall<RuleRow[]>(
      "helpdesk.api.assignment_rule.get_assignment_rules_list"
    );
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load rules";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function resetForm(doc?: Record<string, unknown>) {
  form.name = String(doc?.name || "");
  form.description = String(doc?.description || "");
  form.disabled = !!doc?.disabled;
  form.priority = Number(doc?.priority || 0);
  form.rule = String(doc?.rule || "Round Robin");
  form.assign_condition = String(doc?.assign_condition || "");
  form.unassign_condition = String(doc?.unassign_condition || "");
  form.users = Array.isArray(doc?.users) ? (doc.users as string[]).join("\n") : "";
}

function openCreate() {
  editing.value = null;
  resetForm();
  dialog.value = true;
}

async function openEdit(name: string) {
  editing.value = name;
  const doc = await frappeCall<Record<string, unknown>>(
    "helpdesk.api.assignment_rule.get_assignment_rule",
    { name }
  );
  resetForm(doc);
  dialog.value = true;
}

async function save() {
  saving.value = true;
  error.value = null;
  const users = form.users
    .split(/[\n,]+/)
    .map((u) => u.trim())
    .filter(Boolean);
  try {
    await frappeCall("helpdesk.api.assignment_rule.save_assignment_rule", {
      name: editing.value || form.name || undefined,
      description: form.description,
      disabled: form.disabled ? 1 : 0,
      priority: form.priority,
      rule: form.rule,
      assign_condition: form.assign_condition,
      unassign_condition: form.unassign_condition,
      users,
    });
    dialog.value = false;
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
  } finally {
    saving.value = false;
  }
}

onMounted(fetch);
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <div>
        <div class="text-subtitle-1 font-weight-bold">Assignment rules</div>
        <div class="text-caption text-medium-emphasis">
          Auto-assign HD Tickets by round robin or load balancing.
        </div>
      </div>
      <v-btn color="primary" prepend-icon="mdi-plus" size="small" @click="openCreate">
        New rule
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="rows"
      :loading="loading"
      density="compact"
      :headers="[
        { title: 'Name', key: 'name' },
        { title: 'Rule', key: 'rule' },
        { title: 'Priority', key: 'priority' },
        { title: 'Disabled', key: 'disabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.disabled="{ item }">
        <v-chip size="x-small" :color="item.disabled ? 'default' : 'success'" variant="tonal">
          {{ item.disabled ? "Off" : "On" }}
        </v-chip>
      </template>
      <template #item.actions="{ item }">
        <IconActionButton
          label="Edit"
          icon="mdi-pencil-outline"
          @click="openEdit(String(item.name))"
        />
      </template>
    </SearchableDataTable>

    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="640" persistent>
    <v-card>
      <v-card-title>{{ editing ? "Edit" : "New" }} assignment rule</v-card-title>
      <v-card-text>
        <v-text-field
          v-model="form.name"
          label="Name"
          density="compact"
          :disabled="!!editing"
          class="mb-2"
        />
        <v-textarea v-model="form.description" label="Description" rows="2" density="compact" class="mb-2" />
        <v-select v-model="form.rule" :items="ruleOptions" label="Rule type" density="compact" class="mb-2" />
        <v-text-field v-model.number="form.priority" label="Priority" type="number" density="compact" class="mb-2" />
        <v-switch v-model="form.disabled" label="Disabled" color="primary" density="compact" class="mb-2" />
        <v-textarea
          v-model="form.assign_condition"
          label="Assign condition (Python)"
          rows="3"
          density="compact"
          class="mb-2"
        />
        <v-textarea
          v-model="form.unassign_condition"
          label="Unassign condition (Python)"
          rows="2"
          density="compact"
          class="mb-2"
        />
        <v-textarea
          v-model="form.users"
          label="Users (one email per line)"
          rows="3"
          density="compact"
        />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
