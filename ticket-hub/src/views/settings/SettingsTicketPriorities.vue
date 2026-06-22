<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  useTicketPrioritiesStore,
  type TicketPriorityForm,
} from "@/stores/ticketPriorities";
import IconActionButton from "@/components/IconActionButton.vue";

const priorities = useTicketPrioritiesStore();
const dialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<TicketPriorityForm>(priorities.emptyForm());
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

onMounted(() => priorities.fetchForSettings());

function resetForm(source: TicketPriorityForm) {
  Object.assign(form, source);
}

async function openCreate() {
  editingName.value = null;
  resetForm(priorities.emptyForm());
  formError.value = null;
  saved.value = false;
  dialog.value = true;
}

async function openEdit(name: string) {
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm(await priorities.loadForm(name));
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
      await priorities.saveExisting(editingName.value, form);
    } else {
      await priorities.create(form);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = priorities.error;
  }
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  try {
    await priorities.remove(deleteTarget.value);
    deleteTarget.value = null;
    saved.value = true;
  } catch {
    formError.value = priorities.error;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Ticket priorities</span>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openCreate">
        New priority
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="priorities.rows"
      :loading="priorities.loading"
      density="compact"
      :headers="[
        { title: 'Name', key: 'name' },
        { title: 'Order', key: 'integer_value' },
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
      v-if="priorities.error && !dialog"
      type="error"
      variant="tonal"
      :text="priorities.error"
      class="ma-4"
    />
    <v-alert v-if="saved" type="success" variant="tonal" text="Priority saved." class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="520" persistent>
    <v-card>
      <v-card-title>{{ editingName ? "Edit priority" : "New priority" }}</v-card-title>
      <v-card-text>
        <v-text-field
          v-model="form.name"
          label="Name"
          density="compact"
          required
          class="mb-2"
        />
        <v-text-field
          v-model.number="form.integer_value"
          label="Order (higher = more urgent)"
          type="number"
          density="compact"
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
        <v-btn color="primary" :loading="priorities.saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog
    :model-value="!!deleteTarget"
    max-width="420"
    @update:model-value="(v) => !v && (deleteTarget = null)"
  >
    <v-card>
      <v-card-title>Delete priority?</v-card-title>
      <v-card-text>
        This removes <strong>{{ deleteTarget }}</strong>. Deletion is blocked if any tickets
        still use this priority.
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
        <v-btn color="error" :loading="priorities.saving" @click="executeDelete">Delete</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
