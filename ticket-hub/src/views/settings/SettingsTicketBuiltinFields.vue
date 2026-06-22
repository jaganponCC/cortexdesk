<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  useTicketBuiltinFieldsStore,
  type BuiltinFieldForm,
} from "@/stores/ticketBuiltinFields";
import { useToastStore } from "@/stores/toast";
import IconActionButton from "@/components/IconActionButton.vue";

const builtinFields = useTicketBuiltinFieldsStore();
const toast = useToastStore();
const dialog = ref(false);
const addDialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<BuiltinFieldForm>(builtinFields.emptyForm());
const addFieldname = ref("");
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

onMounted(() => builtinFields.fetchForSettings());

function resetForm(source: BuiltinFieldForm) {
  Object.assign(form, source);
}

function openEdit(name: string) {
  const row = builtinFields.rows.find((r) => r.name === name);
  if (!row) return;
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm({
    fieldname: row.fieldname,
    label: row.label,
    options: row.options.join("\n"),
    mandatory: row.mandatory,
    show_on_create: row.show_on_create,
    show_on_detail: row.show_on_detail,
    show_in_list: row.show_in_list,
    enabled: row.enabled !== false,
    idx: row.idx,
  });
  dialog.value = true;
}

function openAdd() {
  addFieldname.value = builtinFields.available[0]?.fieldname || "";
  addDialog.value = true;
}

async function confirmAdd() {
  const item = builtinFields.available.find((a) => a.fieldname === addFieldname.value);
  if (!item) return;
  editingName.value = null;
  resetForm(builtinFields.emptyForm(item.fieldname, item.label));
  addDialog.value = false;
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
  try {
    if (editingName.value) {
      await builtinFields.saveExisting(editingName.value, form);
      toast.success(`Issue field "${form.label.trim()}" updated`);
    } else {
      await builtinFields.create(form);
      toast.success(`Issue field "${form.label.trim()}" created`);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = builtinFields.error;
    if (formError.value) toast.error(formError.value);
  }
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  const name = deleteTarget.value;
  try {
    await builtinFields.remove(name);
    deleteTarget.value = null;
    saved.value = true;
    toast.success(`Issue field "${name}" removed`);
  } catch {
    formError.value = builtinFields.error;
    if (formError.value) toast.error(formError.value);
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Issue fields</span>
      <v-btn
        color="primary"
        size="small"
        prepend-icon="mdi-plus"
        :disabled="!builtinFields.available.length"
        @click="openAdd"
      >
        Add field
      </v-btn>
    </v-card-title>

    <v-alert v-if="formError" type="error" variant="tonal" class="ma-4" :text="formError" />
    <v-alert
      v-if="saved"
      type="success"
      variant="tonal"
      class="ma-4"
      text="Issue fields updated."
      closable
      @click:close="saved = false"
    />

    <SearchableDataTable
      :headers="[
        { title: 'Field', key: 'label' },
        { title: 'Key', key: 'fieldname' },
        { title: 'Create', key: 'show_on_create' },
        { title: 'Detail', key: 'show_on_detail' },
        { title: 'List', key: 'show_in_list' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
      :items="builtinFields.rows"
      :loading="builtinFields.loading"
      density="compact"
    >
      <template #item.show_on_create="{ item }">
        <v-icon :icon="item.show_on_create ? 'mdi-check' : 'mdi-minus'" size="small" />
      </template>
      <template #item.show_on_detail="{ item }">
        <v-icon :icon="item.show_on_detail ? 'mdi-check' : 'mdi-minus'" size="small" />
      </template>
      <template #item.show_in_list="{ item }">
        <v-icon :icon="item.show_in_list ? 'mdi-check' : 'mdi-minus'" size="small" />
      </template>
      <template #item.enabled="{ item }">
        <v-icon :icon="item.enabled !== false ? 'mdi-check' : 'mdi-close'" size="small" />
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

    <v-dialog v-model="addDialog" max-width="420">
      <v-card>
        <v-card-title>Add issue field</v-card-title>
        <v-card-text>
          <v-select
            v-model="addFieldname"
            :items="builtinFields.available"
            item-title="label"
            item-value="fieldname"
            label="Field"
            variant="outlined"
            density="compact"
          />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="addDialog = false">Cancel</v-btn>
          <v-btn color="primary" @click="confirmAdd">Continue</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog v-model="dialog" max-width="520">
      <v-card>
        <v-card-title>{{ editingName ? "Edit field" : "Add field" }}</v-card-title>
        <v-card-text>
          <v-text-field v-model="form.label" label="Label" variant="outlined" density="compact" class="mb-3" />
          <v-textarea
            v-if="['health_status', 'milestone'].includes(form.fieldname)"
            v-model="form.options"
            label="Options (one per line)"
            variant="outlined"
            density="compact"
            rows="4"
            class="mb-3"
          />
          <v-checkbox v-model="form.mandatory" label="Mandatory" density="compact" hide-details />
          <v-checkbox v-model="form.show_on_create" label="Show on create" density="compact" hide-details />
          <v-checkbox v-model="form.show_on_detail" label="Show on detail" density="compact" hide-details />
          <v-checkbox v-model="form.show_in_list" label="Show in list" density="compact" hide-details />
          <v-checkbox v-model="form.enabled" label="Enabled" density="compact" hide-details />
          <v-text-field
            v-model.number="form.idx"
            label="Order"
            type="number"
            variant="outlined"
            density="compact"
            class="mt-3"
          />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
          <v-btn color="primary" :loading="builtinFields.saving" @click="save">Save</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="!!deleteTarget" max-width="400" @update:model-value="deleteTarget = null">
      <v-card>
        <v-card-title>Remove field?</v-card-title>
        <v-card-text>This hides the field from create/detail views. You can add it again later.</v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
          <v-btn color="error" variant="tonal" @click="executeDelete">Remove</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>
