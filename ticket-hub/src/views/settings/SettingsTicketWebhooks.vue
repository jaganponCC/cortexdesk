<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { frappeCall } from "@/api/frappe";
import IconActionButton from "@/components/IconActionButton.vue";
import { useWorkspaceStore } from "@/stores/workspace";

interface WebhookRow {
  name: string;
  label: string;
  webhook_url: string;
  enabled?: number;
  events?: string;
  cc_organization?: string;
}

const ws = useWorkspaceStore();
const rows = ref<WebhookRow[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const dialog = ref(false);
const editing = ref<string | null>(null);

const form = reactive({
  label: "",
  webhook_url: "",
  secret: "",
  enabled: true,
  events: ["create", "update", "status_change"] as string[],
});

const eventOptions = [
  { title: "Ticket created", value: "create" },
  { title: "Ticket updated", value: "update" },
  { title: "Status changed", value: "status_change" },
];

async function fetch() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeCall<WebhookRow[]>(
      "helpdesk.api.ticket_webhooks.list_ticket_webhooks"
    );
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load webhooks";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editing.value = null;
  form.label = "";
  form.webhook_url = "";
  form.secret = "";
  form.enabled = true;
  form.events = ["create", "update", "status_change"];
  dialog.value = true;
}

function parseEvents(raw?: string): string[] {
  if (!raw) return ["create", "update", "status_change"];
  return raw.split(",").map((e) => e.trim()).filter(Boolean);
}

function openEdit(row: WebhookRow) {
  editing.value = row.name;
  form.label = row.label;
  form.webhook_url = row.webhook_url;
  form.secret = "";
  form.enabled = !!row.enabled;
  form.events = parseEvents(row.events);
  dialog.value = true;
}

async function save() {
  saving.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.ticket_webhooks.save_ticket_webhook", {
      name: editing.value || undefined,
      label: form.label,
      webhook_url: form.webhook_url,
      secret: form.secret || undefined,
      enabled: form.enabled ? 1 : 0,
      events: form.events.join(","),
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
  if (!confirm(`Delete webhook ${name}?`)) return;
  await frappeCall("helpdesk.api.ticket_webhooks.delete_ticket_webhook", { name });
  await fetch();
}

onMounted(fetch);
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <div>
        <div class="text-subtitle-1 font-weight-bold">Ticket webhooks</div>
        <div class="text-caption text-medium-emphasis">
          POST ticket events to external systems (scoped to active workspace when set).
        </div>
      </div>
      <v-btn color="primary" prepend-icon="mdi-plus" size="small" @click="openCreate">
        New webhook
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :items="rows"
      :loading="loading"
      density="compact"
      :headers="[
        { title: 'Label', key: 'label' },
        { title: 'URL', key: 'webhook_url' },
        { title: 'Events', key: 'events' },
        { title: 'Enabled', key: 'enabled' },
        { title: '', key: 'actions', sortable: false },
      ]"
    >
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

  <v-dialog v-model="dialog" max-width="560" persistent>
    <v-card>
      <v-card-title>{{ editing ? "Edit" : "New" }} webhook</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.label" label="Label" density="compact" class="mb-2" />
        <v-text-field v-model="form.webhook_url" label="Webhook URL" density="compact" class="mb-2" />
        <v-text-field
          v-model="form.secret"
          label="Signing secret (optional)"
          type="password"
          density="compact"
          class="mb-2"
        />
        <v-select
          v-model="form.events"
          :items="eventOptions"
          item-title="title"
          item-value="value"
          label="Events"
          density="compact"
          multiple
          chips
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
