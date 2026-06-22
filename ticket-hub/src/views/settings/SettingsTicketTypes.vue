<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useTicketPrioritiesStore } from "@/stores/ticketPriorities";
import { useTicketTypesStore, type TicketTypeForm } from "@/stores/ticketTypes";
import IconActionButton from "@/components/IconActionButton.vue";

const types = useTicketTypesStore();
const priorities = useTicketPrioritiesStore();
const dialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<TicketTypeForm>(types.emptyForm());
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

const priorityItems = computed(() =>
  priorities.rows.filter((p) => !p.disabled).map((p) => ({ title: p.name, value: p.name }))
);

onMounted(async () => {
  await priorities.fetchForSettings();
  await types.fetchForSettings();
});

function resetForm(source: TicketTypeForm) {
  Object.assign(form, source);
}

async function openCreate() {
  editingName.value = null;
  resetForm(types.emptyForm());
  formError.value = null;
  saved.value = false;
  dialog.value = true;
}

async function openEdit(name: string) {
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm(await types.loadForm(name));
  dialog.value = true;
}

async function save() {
  formError.value = null;
  saved.value = false;
  if (!form.name.trim()) {
    formError.value = "Name is required";
    return;
  }
  try {
    if (editingName.value) {
      await types.saveExisting(editingName.value, form);
    } else {
      await types.create(form);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = types.error;
  }
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  try {
    await types.remove(deleteTarget.value);
    deleteTarget.value = null;
    saved.value = true;
  } catch {
    formError.value = types.error;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Types of issue</span>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openCreate">
        New type
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="types.rows"
      :loading="types.loading"
      density="compact"
      :headers="[
        { title: 'Name', key: 'name' },
        { title: 'Default priority', key: 'priority' },
        { title: 'Scope', key: 'cc_organization' },
        { title: 'Enabled', key: 'disabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.cc_organization="{ item }">
        <v-chip size="x-small" variant="tonal" :color="item.cc_organization ? 'primary' : 'secondary'">
          {{ item.cc_organization ? "Workspace" : "Global" }}
        </v-chip>
      </template>
      <template #item.disabled="{ item }">
        <v-chip size="small" :color="item.disabled ? 'secondary' : 'success'" variant="tonal">
          {{ item.disabled ? "No" : "Yes" }}
        </v-chip>
      </template>
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton
            label="Edit"
            icon="mdi-pencil-outline"
            :disabled="!!item.is_system"
            @click="openEdit(item.name)"
          />
          <IconActionButton
            v-if="types.isDeletable(item)"
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="deleteTarget = item.name"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert
      v-if="types.error && !dialog"
      type="error"
      variant="tonal"
      :text="types.error"
      class="ma-4"
    />
    <v-alert v-if="saved" type="success" variant="tonal" text="Issue type saved." class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="520" persistent>
    <v-card>
      <v-card-title>{{ editingName ? "Edit issue type" : "New issue type" }}</v-card-title>
      <v-card-text>
        <v-text-field
          v-model="form.name"
          label="Name"
          density="compact"
          required
          class="mb-2"
        />
        <v-select
          v-model="form.priority"
          :items="priorityItems"
          item-title="title"
          item-value="value"
          label="Default priority (optional)"
          density="compact"
          clearable
          class="mb-2"
        />
        <v-textarea
          v-model="form.description"
          label="Description"
          rows="2"
          density="compact"
          class="mb-2"
        />
        <v-switch v-model="form.disabled" label="Disabled" density="compact" hide-details />
        <v-alert v-if="formError" type="error" variant="tonal" :text="formError" class="mt-3" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="types.saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog
    :model-value="!!deleteTarget"
    max-width="420"
    @update:model-value="(v) => !v && (deleteTarget = null)"
  >
    <v-card>
      <v-card-title>Delete issue type?</v-card-title>
      <v-card-text>
        This removes <strong>{{ deleteTarget }}</strong>. Deletion is blocked if any tickets
        still use this type.
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
        <v-btn color="error" :loading="types.saving" @click="executeDelete">Delete</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
