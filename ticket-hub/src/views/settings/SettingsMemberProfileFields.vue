<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import IconActionButton from "@/components/IconActionButton.vue";
import {
  useMemberProfileFieldsStore,
  type MemberProfileFieldForm,
} from "@/stores/memberProfileFields";

const fields = useMemberProfileFieldsStore();
const dialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<MemberProfileFieldForm>(fields.emptyForm());
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

const fieldtypeItems = [
  { title: "Text (single line)", value: "Data" },
  { title: "Dropdown (select)", value: "Select" },
  { title: "Text (multi line)", value: "Text" },
];

onMounted(() => fields.fetchForSettings());

function resetForm(source: MemberProfileFieldForm) {
  Object.assign(form, source);
}

function slugifyFieldname(label: string) {
  return label
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .replace(/^[0-9]+/, "");
}

async function openCreate() {
  editingName.value = null;
  resetForm(fields.emptyForm());
  formError.value = null;
  saved.value = false;
  dialog.value = true;
}

async function openEdit(name: string) {
  const row = fields.rows.find((r) => r.name === name);
  if (!row) return;
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm(fields.toForm(row));
  dialog.value = true;
}

async function save() {
  formError.value = null;
  saved.value = false;
  if (!form.label.trim()) {
    formError.value = "Label is required";
    return;
  }
  if (!editingName.value && !form.fieldname.trim()) {
    form.fieldname = slugifyFieldname(form.label);
  }
  if (!form.fieldname.trim()) {
    formError.value = "Fieldname is required";
    return;
  }
  if (form.fieldtype === "Select" && !form.options.trim()) {
    formError.value = "Add at least one option (one per line)";
    return;
  }
  try {
    if (editingName.value) {
      await fields.saveExisting(editingName.value, form);
    } else {
      await fields.create(form);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = fields.error;
  }
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  try {
    await fields.remove(deleteTarget.value);
    deleteTarget.value = null;
    saved.value = true;
  } catch {
    formError.value = fields.error;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <div>
        <span class="text-subtitle-1 font-weight-bold">Member profile fields</span>
        <p class="text-caption text-medium-emphasis mb-0">
          Optional fields shown when creating members and on member profiles. Other organisations
          can add their own fields (e.g. staff type, position, department).
        </p>
      </div>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openCreate">
        New field
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :headers="[
        { title: 'Label', key: 'label' },
        { title: 'Fieldname', key: 'fieldname' },
        { title: 'Type', key: 'fieldtype' },
        { title: 'Create', key: 'show_on_create' },
        { title: 'List', key: 'show_in_list' },
        { title: 'Profile', key: 'show_on_profile' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
      :items="fields.rows"
      :loading="fields.loading"
      density="compact"
      item-value="name"
    >
      <template #item.show_on_create="{ item }">
        {{ item.show_on_create ? "Yes" : "No" }}
      </template>
      <template #item.show_in_list="{ item }">
        {{ item.show_in_list ? "Yes" : "No" }}
      </template>
      <template #item.show_on_profile="{ item }">
        {{ item.show_on_profile ? "Yes" : "No" }}
      </template>
      <template #item.enabled="{ item }">
        {{ item.enabled ? "Yes" : "No" }}
      </template>
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton label="Edit" icon="mdi-pencil-outline" @click="openEdit(item.name)" />
          <IconActionButton
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="deleteTarget = item.name"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert v-if="saved" type="success" variant="tonal" class="ma-4" text="Saved." />
    <v-alert v-if="formError" type="error" variant="tonal" class="ma-4" :text="formError" />

    <v-dialog v-model="dialog" max-width="560">
      <v-card>
        <v-card-title>{{ editingName ? "Edit field" : "New field" }}</v-card-title>
        <v-card-text>
          <v-text-field v-model="form.label" label="Label" density="compact" class="mb-2" />
          <v-text-field
            v-model="form.fieldname"
            label="Fieldname"
            density="compact"
            class="mb-2"
            :disabled="!!editingName"
            hint="Lowercase letters, numbers, underscores"
            persistent-hint
          />
          <v-select
            v-model="form.fieldtype"
            :items="fieldtypeItems"
            label="Field type"
            density="compact"
            class="mb-2"
          />
          <v-textarea
            v-if="form.fieldtype === 'Select'"
            v-model="form.options"
            label="Options (one per line)"
            rows="3"
            density="compact"
            class="mb-2"
          />
          <v-text-field v-model.number="form.idx" label="Order" type="number" density="compact" class="mb-2" />
          <v-checkbox v-model="form.show_on_create" label="Show when creating member" hide-details />
          <v-checkbox v-model="form.show_in_list" label="Show in members list" hide-details />
          <v-checkbox v-model="form.show_on_profile" label="Show on member profile" hide-details />
          <v-checkbox v-model="form.enabled" label="Enabled" hide-details />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
          <v-btn color="primary" @click="save">Save</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="!!deleteTarget" max-width="420" @update:model-value="(v) => !v && (deleteTarget = null)">
      <v-card>
        <v-card-title>Delete field?</v-card-title>
        <v-card-text>
          Existing member data for this field is kept in storage but will no longer be shown.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
          <v-btn color="error" @click="executeDelete">Delete</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>

<style scoped>
.gap-1 {
  gap: 4px;
}
.gap-2 {
  gap: 8px;
}
</style>
