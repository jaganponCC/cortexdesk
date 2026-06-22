<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  useTicketStatusesStore,
  type TicketStatusForm,
} from "@/stores/ticketStatuses";
import { STATUS_ADMIN_LABEL } from "@/utils/terminology";
import IconActionButton from "@/components/IconActionButton.vue";

const statuses = useTicketStatusesStore();
const dialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<TicketStatusForm>(statuses.emptyForm());
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

const categoryOptions = ["Open", "Paused", "Resolved"];
const colorOptions = [
  "Black",
  "Gray",
  "Blue",
  "Green",
  "Red",
  "Pink",
  "Orange",
  "Amber",
  "Yellow",
  "Cyan",
  "Teal",
  "Violet",
  "purple",
];

const isClosed = (name: string, label?: string) =>
  name === "Closed" || label === "Closed";

onMounted(() => statuses.fetchForSettings());

function resetForm(source: TicketStatusForm) {
  Object.assign(form, source);
}

async function openCreate() {
  editingName.value = null;
  resetForm(statuses.emptyForm());
  formError.value = null;
  saved.value = false;
  dialog.value = true;
}

async function openEdit(name: string) {
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm(await statuses.loadForm(name));
  dialog.value = true;
}

async function save() {
  formError.value = null;
  saved.value = false;
  if (!form.label_agent.trim()) {
    formError.value = "Label is required";
    return;
  }
  if (form.different_view && !form.label_customer.trim()) {
    formError.value = "Customer label is required";
    return;
  }
  try {
    if (editingName.value) {
      await statuses.saveExisting(editingName.value, form);
    } else {
      await statuses.create(form);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = statuses.error;
  }
}

async function confirmDelete(name: string) {
  deleteTarget.value = name;
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  try {
    await statuses.remove(deleteTarget.value);
    deleteTarget.value = null;
    saved.value = true;
  } catch {
    formError.value = statuses.error;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Ticket statuses</span>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openCreate">
        New status
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="statuses.rows"
      :loading="statuses.loading"
      density="compact"
      :headers="[
        { title: 'Status', key: 'name' },
        { title: STATUS_ADMIN_LABEL, key: 'label_agent' },
        { title: 'Category', key: 'category' },
        { title: 'Scope', key: 'cc_organization' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.cc_organization="{ item }">
        <v-chip size="x-small" variant="tonal" :color="item.cc_organization ? 'primary' : 'secondary'">
          {{ item.cc_organization ? "Workspace" : "Global" }}
        </v-chip>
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
            v-if="statuses.isOrgScoped(item.name) && !isClosed(item.name, item.label_agent)"
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="confirmDelete(item.name)"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert
      v-if="statuses.error && !dialog"
      type="error"
      variant="tonal"
      :text="statuses.error"
      class="ma-4"
    />
    <v-alert
      v-if="saved"
      type="success"
      variant="tonal"
      text="Ticket status saved."
      class="ma-4"
    />
  </v-card>

  <v-dialog v-model="dialog" max-width="520" persistent>
    <v-card>
      <v-card-title>
        {{ editingName ? "Edit ticket status" : "New ticket status" }}
      </v-card-title>
      <v-card-text>
        <v-text-field
          v-model="form.label_agent"
          label="Label (admin view)"
          density="compact"
          :disabled="!!editingName && isClosed(editingName, form.label_agent)"
          required
          class="mb-2"
        />
        <v-switch
          v-model="form.enabled"
          label="Enabled"
          color="primary"
          density="compact"
          :disabled="isClosed(editingName || '', form.label_agent)"
          class="mb-2"
        />
        <v-text-field
          v-model.number="form.order"
          label="Order"
          type="number"
          density="compact"
          class="mb-2"
        />
        <v-select
          v-model="form.category"
          :items="categoryOptions"
          label="Category"
          density="compact"
          :disabled="!!editingName && isClosed(editingName, form.label_agent)"
          class="mb-2"
        />
        <v-select
          v-model="form.color"
          :items="colorOptions"
          label="Color"
          density="compact"
          class="mb-2"
        />
        <v-switch
          v-model="form.different_view"
          label="Show end users a different view"
          color="primary"
          density="compact"
          :disabled="isClosed(editingName || '', form.label_agent)"
          class="mb-2"
        />
        <v-text-field
          v-if="form.different_view"
          v-model="form.label_customer"
          label="Label (customer view)"
          density="compact"
          required
        />
        <v-alert
          v-if="formError"
          type="error"
          variant="tonal"
          :text="formError"
          class="mt-3"
        />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="statuses.saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog :model-value="!!deleteTarget" max-width="420" @update:model-value="(v) => !v && (deleteTarget = null)">
    <v-card>
      <v-card-title>Delete status?</v-card-title>
      <v-card-text>
        This removes <strong>{{ deleteTarget }}</strong> from your workspace. Deletion is blocked if
        any tickets still use this status.
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
        <v-btn color="error" :loading="statuses.saving" @click="executeDelete">Delete</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
