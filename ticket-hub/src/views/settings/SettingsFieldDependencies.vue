<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { frappeCall, frappeGetList } from "@/api/frappe";
import IconActionButton from "@/components/IconActionButton.vue";

interface DepRow {
  name: string;
  enabled?: number;
  owner?: string;
}

interface FieldOption {
  title: string;
  value: string;
}

interface FieldDependencyData {
  name?: string;
  parent_field?: string;
  child_field?: string;
  enabled?: number;
  parent_child_mapping?: Record<string, string[]>;
  fields_criteria?: Record<string, unknown>;
}

const rows = ref<DepRow[]>([]);
const fieldOptions = ref<FieldOption[]>([]);
const loading = ref(false);
const saving = ref(false);
const dialog = ref(false);
const error = ref<string | null>(null);
const editingName = ref<string | null>(null);
const mappingJson = ref("{}");

const form = reactive({
  parent_field: "",
  child_field: "",
  enabled: true,
});

const isNew = computed(() => !editingName.value);

async function loadFields() {
  const meta = await frappeCall<{ docs?: { fields?: { fieldname: string; label: string; fieldtype: string }[] }[] }>(
    "frappe.desk.form.load.getdoctype",
    { doctype: "HD Ticket", with_parent: 0 }
  );
  const fields = meta?.docs?.[0]?.fields || [];
  const blocked = new Set(["status", "agreement_status"]);
  fieldOptions.value = fields
    .filter(
      (f) =>
        (f.fieldtype === "Select" || f.fieldtype === "Link") &&
        f.fieldname &&
        !blocked.has(f.fieldname)
    )
    .map((f) => ({ title: f.label || f.fieldname, value: f.fieldname }));
}

async function fetch() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeGetList<DepRow>("HD Form Script", {
      fields: ["name", "enabled", "owner"],
      filters: { name: ["like", "Field Dependency-%"] },
      limit: 100,
      order_by: "modified desc",
    });
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load dependencies";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function resetForm() {
  form.parent_field = "";
  form.child_field = "";
  form.enabled = true;
  mappingJson.value = "{}";
}

function openCreate() {
  editingName.value = null;
  resetForm();
  dialog.value = true;
}

async function openEdit(name: string) {
  editingName.value = name;
  error.value = null;
  try {
    const data = await frappeCall<FieldDependencyData>(
      "helpdesk.api.settings.field_dependency.get_field_dependency",
      { name }
    );
    form.parent_field = data.parent_field || "";
    form.child_field = data.child_field || "";
    form.enabled = data.enabled !== 0;
    mappingJson.value = JSON.stringify(data.parent_child_mapping || {}, null, 2);
    dialog.value = true;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load dependency";
  }
}

async function save() {
  if (!form.parent_field || !form.child_field) {
    error.value = "Parent and child fields are required";
    return;
  }
  let mapping: Record<string, string[]>;
  try {
    mapping = JSON.parse(mappingJson.value) as Record<string, string[]>;
  } catch {
    error.value = "Mapping must be valid JSON";
    return;
  }

  saving.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.settings.field_dependency.create_update_field_dependency", {
      parent_field: form.parent_field,
      child_field: form.child_field,
      parent_child_mapping: JSON.stringify(mapping),
      enabled: form.enabled,
      fields_criteria: JSON.stringify({ display: { enabled: false }, mandatory: { enabled: false } }),
    });
    dialog.value = false;
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
  } finally {
    saving.value = false;
  }
}

async function toggle(row: DepRow, enabled: boolean) {
  try {
    const data = await frappeCall<FieldDependencyData>(
      "helpdesk.api.settings.field_dependency.get_field_dependency",
      { name: row.name }
    );
    await frappeCall("helpdesk.api.settings.field_dependency.create_update_field_dependency", {
      parent_field: data.parent_field,
      child_field: data.child_field,
      parent_child_mapping: JSON.stringify(data.parent_child_mapping || {}),
      enabled,
      fields_criteria: JSON.stringify(
        data.fields_criteria || { display: { enabled: false }, mandatory: { enabled: false } }
      ),
    });
    row.enabled = enabled ? 1 : 0;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to update";
  }
}

onMounted(async () => {
  await Promise.all([fetch(), loadFields()]);
});
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Field dependencies</span>
      <v-btn size="small" color="primary" data-testid="field-dependency-new" @click="openCreate">
        New
      </v-btn>
    </v-card-title>
    <v-card-text class="text-body-2 text-medium-emphasis">
      Dynamically filter child field options based on parent field selections on HD Ticket.
    </v-card-text>
    <v-alert v-if="error && !dialog" type="error" variant="tonal" class="mx-4 mb-2">{{ error }}</v-alert>
    <SearchableDataTable
      :items="rows"
      :loading="loading"
      density="compact"
      data-testid="field-dependency-table"
      :headers="[
        { title: 'Name', key: 'name' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.enabled="{ item }">
        <v-switch
          :model-value="!!item.enabled"
          color="primary"
          hide-details
          density="compact"
          @update:model-value="(v) => toggle(item, !!v)"
        />
      </template>
      <template #item.actions="{ item }">
        <IconActionButton
          label="Edit"
          icon="mdi-pencil-outline"
          @click="openEdit(String(item.name))"
        />
      </template>
    </SearchableDataTable>
  </v-card>

  <v-dialog v-model="dialog" max-width="640" persistent>
    <v-card>
      <v-card-title>{{ isNew ? "New field dependency" : "Edit field dependency" }}</v-card-title>
      <v-card-text>
        <v-select
          v-model="form.parent_field"
          :items="fieldOptions"
          item-title="title"
          item-value="value"
          label="Parent field"
          density="compact"
          class="mb-2"
          :disabled="!isNew"
        />
        <v-select
          v-model="form.child_field"
          :items="fieldOptions"
          item-title="title"
          item-value="value"
          label="Child field"
          density="compact"
          class="mb-2"
          :disabled="!isNew"
        />
        <v-switch v-model="form.enabled" label="Enabled" color="primary" class="mb-2" />
        <v-textarea
          v-model="mappingJson"
          label='Parent → child options mapping (JSON, e.g. {"Bug":["UI","API"]})'
          rows="8"
          variant="outlined"
          class="mb-2"
        />
        <v-alert v-if="error" type="error" variant="tonal">{{ error }}</v-alert>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="saving" data-testid="field-dependency-save" @click="save">
          Save
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
