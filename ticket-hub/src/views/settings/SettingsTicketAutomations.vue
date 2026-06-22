<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useTicketPrioritiesStore } from "@/stores/ticketPriorities";
import { useTicketStatusesStore } from "@/stores/ticketStatuses";
import { useWorkspaceStore } from "@/stores/workspace";
import IconActionButton from "@/components/IconActionButton.vue";

interface AutomationRow {
  name: string;
  label: string;
  enabled?: number;
  trigger_event?: string;
  when_status?: string;
  when_priority?: string;
  set_status?: string;
  set_priority?: string;
  assign_user?: string;
}

const ws = useWorkspaceStore();
const statuses = useTicketStatusesStore();
const priorities = useTicketPrioritiesStore();

const rows = ref<AutomationRow[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const dialog = ref(false);
const editing = ref<string | null>(null);

const form = reactive({
  label: "",
  enabled: true,
  trigger_event: "status_change",
  when_status: "",
  when_priority: "",
  set_status: "",
  set_priority: "",
  assign_user: "",
});

const triggerOptions = [
  { title: "Ticket created", value: "create" },
  { title: "Ticket updated", value: "update" },
  { title: "Status changed", value: "status_change" },
  { title: "Priority changed", value: "priority_change" },
  { title: "Ticket assigned", value: "assign" },
];

const statusOptions = computed(() =>
  statuses.rows.map((s) => ({ title: s.name, value: s.name }))
);
const priorityOptions = computed(() =>
  priorities.rows.map((p) => ({ title: p.name, value: p.name }))
);

async function fetch() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeCall<AutomationRow[]>(
      "helpdesk.api.ticket_automation.list_ticket_automations"
    );
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load automations";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editing.value = null;
  form.label = "";
  form.enabled = true;
  form.trigger_event = "status_change";
  form.when_status = "";
  form.when_priority = "";
  form.set_status = "";
  form.set_priority = "";
  form.assign_user = "";
  dialog.value = true;
}

function openEdit(row: AutomationRow) {
  editing.value = row.name;
  form.label = row.label;
  form.enabled = !!row.enabled;
  form.trigger_event = row.trigger_event || "status_change";
  form.when_status = row.when_status || "";
  form.when_priority = row.when_priority || "";
  form.set_status = row.set_status || "";
  form.set_priority = row.set_priority || "";
  form.assign_user = row.assign_user || "";
  dialog.value = true;
}

async function save() {
  saving.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.ticket_automation.save_ticket_automation", {
      name: editing.value || undefined,
      label: form.label,
      enabled: form.enabled ? 1 : 0,
      trigger_event: form.trigger_event,
      when_status: form.when_status || undefined,
      when_priority: form.when_priority || undefined,
      set_status: form.set_status || undefined,
      set_priority: form.set_priority || undefined,
      assign_user: form.assign_user || undefined,
      cc_organization: ws.activeOrganization || undefined,
    });
    dialog.value = false;
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
  } finally {
    saving.value = false;
  }
}

async function remove(name: string) {
  if (!confirm(`Delete automation ${name}?`)) return;
  await frappeCall("helpdesk.api.ticket_automation.delete_ticket_automation", { name });
  await fetch();
}

onMounted(async () => {
  await Promise.all([statuses.fetch(), priorities.fetch(), fetch()]);
});
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <div>
        <div class="text-subtitle-1 font-weight-bold">Ticket automations</div>
        <div class="text-caption text-medium-emphasis">
          If-this-then-that rules on create, update, status/priority change, or assignment (scoped to active workspace when set).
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
        { title: 'Label', key: 'label' },
        { title: 'Trigger', key: 'trigger_event' },
        { title: 'When', key: 'when_status' },
        { title: 'Actions', key: 'set_status' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
      <template #item.when_status="{ item }">
        <span class="text-caption">
          {{
            [item.when_status, item.when_priority].filter(Boolean).join(" · ") || "Any"
          }}
        </span>
      </template>
      <template #item.set_status="{ item }">
        <span class="text-caption">
          {{
            [item.set_status, item.set_priority, item.assign_user].filter(Boolean).join(" · ") ||
            "—"
          }}
        </span>
      </template>
      <template #item.enabled="{ item }">
        <v-chip size="x-small" :color="item.enabled ? 'success' : 'default'" variant="tonal">
          {{ item.enabled ? "On" : "Off" }}
        </v-chip>
      </template>
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton label="Edit" icon="mdi-pencil-outline" @click="openEdit(item)" />
          <IconActionButton
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="remove(String(item.name))"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="640" persistent>
    <v-card>
      <v-card-title>{{ editing ? "Edit" : "New" }} automation</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.label" label="Label" density="compact" class="mb-2" />
        <v-select
          v-model="form.trigger_event"
          :items="triggerOptions"
          item-title="title"
          item-value="value"
          label="Trigger"
          density="compact"
          class="mb-2"
        />
        <v-select
          v-model="form.when_status"
          :items="statusOptions"
          item-title="title"
          item-value="value"
          label="When status is (optional)"
          density="compact"
          clearable
          class="mb-2"
        />
        <v-select
          v-model="form.when_priority"
          :items="priorityOptions"
          item-title="title"
          item-value="value"
          label="When priority is (optional)"
          density="compact"
          clearable
          class="mb-2"
        />
        <v-divider class="my-3" />
        <v-select
          v-model="form.set_status"
          :items="statusOptions"
          item-title="title"
          item-value="value"
          label="Set status to"
          density="compact"
          clearable
          class="mb-2"
        />
        <v-select
          v-model="form.set_priority"
          :items="priorityOptions"
          item-title="title"
          item-value="value"
          label="Set priority to"
          density="compact"
          clearable
          class="mb-2"
        />
        <v-text-field
          v-model="form.assign_user"
          label="Assign to user (email)"
          density="compact"
          class="mb-2"
        />
        <v-switch v-model="form.enabled" label="Enabled" color="primary" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
