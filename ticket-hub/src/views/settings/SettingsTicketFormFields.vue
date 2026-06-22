<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  useTicketFormFieldsStore,
  type TicketFormFieldForm,
} from "@/stores/ticketFormFields";
import { useToastStore } from "@/stores/toast";
import IconActionButton from "@/components/IconActionButton.vue";

const fields = useTicketFormFieldsStore();
const toast = useToastStore();
const dialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<TicketFormFieldForm>(fields.emptyForm());
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

const fieldtypeOptions = ["Text", "Dropdown", "MultiSelect"];

onMounted(() => fields.fetchForSettings());

function resetForm(source: TicketFormFieldForm) {
  Object.assign(form, source);
}

function slugifyLabel() {
  if (!editingName.value && form.label && !form.fieldname) {
    form.fieldname = form.label
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "");
  }
}

async function openCreate() {
  editingName.value = null;
  resetForm(fields.emptyForm());
  formError.value = null;
  saved.value = false;
  dialog.value = true;
}

async function openEdit(name: string) {
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm(await fields.loadForm(name));
  dialog.value = true;
}

async function save() {
  formError.value = null;
  saved.value = false;
  if (!form.label.trim()) {
    formError.value = "Label is required";
    toast.error(formError.value);
    return;
  }
  if (!form.fieldname.trim()) {
    formError.value = "Fieldname is required";
    toast.error(formError.value);
    return;
  }
  if (
    ["Dropdown", "MultiSelect"].includes(form.fieldtype) &&
    !form.options.trim()
  ) {
    formError.value = "Add at least one option";
    toast.error(formError.value);
    return;
  }
  try {
    if (editingName.value) {
      await fields.saveExisting(editingName.value, form);
      toast.success(`Custom field "${form.label.trim()}" updated`);
    } else {
      await fields.create(form);
      toast.success(`Custom field "${form.label.trim()}" created`);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = fields.error;
    if (formError.value) toast.error(formError.value);
  }
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  const name = deleteTarget.value;
  try {
    await fields.remove(name);
    deleteTarget.value = null;
    saved.value = true;
    toast.success(`Custom field "${name}" deleted`);
  } catch {
    formError.value = fields.error;
    if (formError.value) toast.error(formError.value);
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Custom ticket form</span>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openCreate">
        New field
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="fields.rows"
      :loading="fields.loading"
      density="compact"
      :headers="[
        { title: 'Label', key: 'label' },
        { title: 'Fieldname', key: 'fieldname' },
        { title: 'Type', key: 'fieldtype' },
        { title: 'Mandatory', key: 'mandatory' },
        { title: 'Create', key: 'show_on_create' },
        { title: 'Detail', key: 'show_on_detail' },
        { title: 'List', key: 'show_in_list' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.mandatory="{ item }">
        {{ item.mandatory ? "Yes" : "No" }}
      </template>
      <template #item.show_on_create="{ item }">
        {{ item.show_on_create ? "Yes" : "No" }}
      </template>
      <template #item.show_on_detail="{ item }">
        {{ item.show_on_detail ? "Yes" : "No" }}
      </template>
      <template #item.show_in_list="{ item }">
        {{ item.show_in_list ? "Yes" : "No" }}
      </template>
      <template #item.enabled="{ item }">
        <v-chip size="small" :color="item.enabled ? 'success' : 'secondary'" variant="tonal">
          {{ item.enabled ? "Yes" : "No" }}
        </v-chip>
      </template>
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton
            label="Edit"
            icon="mdi-pencil-outline"
            @click="openEdit(item.name)"
          />
          <IconActionButton
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="deleteTarget = item.name"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert
      v-if="fields.error && !dialog"
      type="error"
      variant="tonal"
      :text="fields.error"
      class="ma-4"
    />
    <v-alert v-if="saved" type="success" variant="tonal" text="Saved" class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="640">
    <v-card>
      <v-card-title>{{ editingName ? "Edit field" : "New field" }}</v-card-title>
      <v-card-text>
        <v-row dense>
          <v-col cols="12" md="6">
            <v-text-field
              v-model="form.label"
              label="Label"
              density="compact"
              required
              @blur="slugifyLabel"
            />
          </v-col>
          <v-col cols="12" md="6">
            <v-text-field
              v-model="form.fieldname"
              label="Fieldname"
              hint="Lowercase slug (e.g. site_code)"
              density="compact"
              required
            />
          </v-col>
          <v-col cols="12" md="6">
            <v-select
              v-model="form.fieldtype"
              :items="fieldtypeOptions"
              label="Field type"
              density="compact"
            />
          </v-col>
          <v-col cols="12" md="6">
            <v-text-field v-model.number="form.idx" label="Order" type="number" density="compact" />
          </v-col>
          <v-col v-if="['Dropdown', 'MultiSelect'].includes(form.fieldtype)" cols="12">
            <v-textarea
              v-model="form.options"
              label="Options"
              hint="One option per line"
              rows="4"
              density="compact"
            />
          </v-col>
          <v-col cols="12">
            <v-switch v-model="form.mandatory" label="Mandatory" density="compact" hide-details />
            <v-switch v-model="form.show_on_create" label="Show on create" density="compact" hide-details />
            <v-switch v-model="form.show_on_detail" label="Show on detail" density="compact" hide-details />
            <v-switch v-model="form.show_in_list" label="Show in list" density="compact" hide-details />
            <v-switch v-model="form.enabled" label="Enabled" density="compact" hide-details />
          </v-col>
        </v-row>
        <v-alert v-if="formError" type="error" variant="tonal" :text="formError" class="mt-3" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="fields.saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog :model-value="!!deleteTarget" max-width="420" @update:model-value="(v) => !v && (deleteTarget = null)">
    <v-card>
      <v-card-title>Delete field?</v-card-title>
      <v-card-text>This removes the field from new tickets. Existing ticket values are kept in storage.</v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
        <v-btn color="error" :loading="fields.saving" @click="executeDelete">Delete</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
